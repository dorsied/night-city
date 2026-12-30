"""District: new_otso. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *
from city import kit

# =====================================================================================
# NEW OTSO: the battleground where every subculture meets. Low (nothing above ~14 m but
# the dome and two cranes), gritty and open: wide cracked asphalt, big plazas, the dome
# arena on its moat, a skate plaza with ramps and graffiti walls, a fire-barrel gathering
# yard with tarps, container stacks, scaffolding and unfinished concrete frames.
# Light is dim sodium orange plus graffiti colour; the arena is the one bright thing.
# =====================================================================================
ARENA = (1265, 240)   # map px; the largest circle that fits inside the zone
SKATE = (960, 120)
YARD = (1450, 470)
CRANES = [(860, 70), (1400, 560)]


def graffiti_mat(name, base):
    a = np.zeros((64, 64, 3)); a[:] = base; a += (R.random((64, 64, 1)) - 0.5) * 30
    a[::16] -= 20
    for _ in range(14):   # tags and throw-ups on the lower half
        col = np.array(AD_COLS[R.integers(len(AD_COLS))], float) * 0.85
        cx, cy, rx, ry = R.integers(4, 60), R.integers(34, 62), R.integers(3, 9), R.integers(2, 5)
        yy, xx = np.mgrid[0:64, 0:64]
        a[((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1] = col
        a[(abs(yy - cy) < 1) & (abs(xx - cx) < rx + 3)] = (20, 20, 24)
    return mat(name, to_image(name, u8(a)))


def lot_mat(name):
    """Cracked concrete lot with faded parking / court lines."""
    s = 32; a = np.zeros((s, s, 3)); a[:] = (96, 94, 90); a += (R.random((s, s, 1)) - 0.5) * 26
    for _ in range(5):   # cracks: short random walks
        y, x = R.integers(0, s, 2)
        for _ in range(14):
            a[y % s, x % s] = (54, 52, 50); y += R.integers(-1, 2); x += R.integers(0, 2)
    a[:, ::16] = (168, 160, 120)   # faded paint lines
    return mat(name, to_image(name, u8(a)))


def quarter_pipe(b, x, y, a, w, h, m, deck, z0=0.35):
    """Skate ramp standing on z0: curved face rising towards local +y, flat deck on top."""
    prof = [(0.0, 0.0), (h * 0.55, h * 0.16), (h * 0.85, h * 0.5), (h, h)]   # (v, z), v into the ramp
    P = lambda u, v, z: (*rot(x, y, a, u, v - h / 2), z + z0)
    for (v0, z0), (v1, z1) in zip(prof, prof[1:]):
        b.face([P(-w / 2, v0, z0), P(w / 2, v0, z0), P(w / 2, v1, z1), P(-w / 2, v1, z1)], [(0, 0), (w / 4, 0), (w / 4, 1), (0, 1)], m)
    b.face([P(-w / 2, h, h), P(w / 2, h, h), P(w / 2, h + 1.2, h), P(-w / 2, h + 1.2, h)], [(0, 0), (1, 0), (1, 1), (0, 1)], deck)
    b.tube(P(-w / 2, h, h), P(w / 2, h, h), 0.06, deck, segs=6)   # steel coping on the lip
    b.face([P(w / 2, h + 1.2, 0), P(-w / 2, h + 1.2, 0), P(-w / 2, h + 1.2, h), P(w / 2, h + 1.2, h)], [(0, 0), (w / 4, 0), (w / 4, h / 4), (0, h / 4)], m)
    for s in (-1, 1):
        side = [P(s * w / 2, v, z) for v, z in prof] + [P(s * w / 2, h + 1.2, h), P(s * w / 2, h + 1.2, 0)]
        b.face(side if s > 0 else side[::-1], [(q[0] / 4, q[2] / 4) for q in side], m)


def infill(blocks, slots, excl, n, tries=5000):
    """Improvised low structures dropped inside blocks wherever there is room (rank 3:
    never on a main street, so no ads)."""
    P = POLY["new_otso"]; placed = [obb(x, y, a, w, d) for x, y, a, w, d, _ in slots]; out = []
    xs = [q[0] for q in P]; ys = [q[1] for q in P]
    for _ in range(tries):
        if len(out) >= n: break
        x, y = R.uniform(min(xs), max(xs)), R.uniform(min(ys), max(ys))
        blk = next((bk for bk in blocks if pip((x, y), [q for q, _ in bk])), None)
        if blk is None: continue
        pts = [q for q, _ in blk]
        e = max(range(len(blk)), key=lambda i: math.dist(blk[i][0], blk[(i + 1) % len(blk)][0]))
        a = math.atan2(blk[(e + 1) % len(blk)][0][1] - blk[e][0][1], blk[(e + 1) % len(blk)][0][0] - blk[e][0][0]) + R.uniform(-0.3, 0.3)
        w, d = R.uniform(8, 20), R.uniform(7, 13); fp = obb(x, y, a, w, d)
        if all(pip(q, pts) and dedge(q, pts) > 1.5 and dedge(q, P) > 6 for q in fp) and not any(excl.hit(q, 2) for q in fp + [(x, y)]) \
                and not any(overlap(fp, o) for o in placed):
            placed.append(fp); out.append((x, y, a, w, d, 3))
    return out


# --- pear 2026-12-20: solid, detailed, gritty (Deadlock-like chunky geometry) ---------------
def materials(cont, sodium):
    tx_ = lambda n_, c_: plain(n_, c_, 6)
    reg = lambda n_, **kw: kit.register(mat(n_, color=kw["wall"]), kit.Spec(**kw))
    return dict(
        cont=cont, sodium=sodium,
        # squats: grey panel blocks, stained render, old brick; some balconies, few lit windows
        squats=Picker([
            reg("NO_SquatGrey", wall=(128, 126, 120), bay=3.2, storey=3.0, win=(0.28, 0.3, 0.72, 0.75), band=(100, 98, 94),
                wall_set="concrete_panels", lit=0.2),
            reg("NO_SquatStained", wall=(112, 104, 96), bay=2.8, storey=3.0, win=(0.33, 0.35, 0.67, 0.75), wall_set="concrete_wall", lit=0.15),
            reg("NO_SquatBrick", wall=(122, 84, 68), bay=3.4, storey=3.0, win=(0.3, 0.28, 0.7, 0.78), balcony=(86, 86, 88),
                wall_set="brick", lit=0.25),
            reg("NO_SquatPale", wall=(150, 146, 136), bay=3.6, storey=3.0, win=(0.25, 0.3, 0.75, 0.78), balcony=(104, 104, 104),
                wall_set="concrete_panels", lit=0.2),
            reg("NO_SquatOchre", wall=(150, 126, 92), bay=3.0, storey=3.0, win=(0.3, 0.3, 0.7, 0.8), band=(120, 116, 110),
                wall_set="concrete_wall", lit=0.2)]),
        # warehouses: one tall storey, a strip of clerestory windows high up, no kit door (roller door instead)
        wares=Picker([
            reg("NO_WareGrey", wall=(110, 112, 108), bay=5.0, storey=8.0, win=(0.2, 0.7, 0.8, 0.88), wall_set="concrete_wall", door=False, lit=0.1),
            reg("NO_WareBrick", wall=(128, 92, 76), bay=4.5, storey=8.0, win=(0.25, 0.7, 0.75, 0.88), wall_set="brick", door=False, lit=0.1),
            reg("NO_WarePanel", wall=(96, 104, 110), bay=5.5, storey=8.0, win=(0.15, 0.72, 0.85, 0.86), wall_set="concrete_panels",
                door=False, lit=0.1)]),
        roof=M_roof,
        corr_roof=mat("NO_CorrRoof", tx_("tx_nocorroof", (92, 96, 98)), rough=0.6, metal=0.4),
        shutter=mat("NO_ShutterCorr", tx_("tx_noshutter", (120, 124, 126)), rough=0.6, metal=0.4),
        gable=mat("NO_GableConcrete", tx_("tx_nogable", (106, 106, 102))),
        frame=mat("NO_FrameMetal", tx_("tx_noframe", (60, 60, 64)), rough=0.5, metal=0.5),
        steel=mat("NO_SteelMetal", tx_("tx_nosteel", (120, 120, 118)), rough=0.5, metal=0.5),
        rust=mat("NO_RustMetal", tx_("tx_norustm", (118, 70, 50)), rough=0.7, metal=0.3),
        yellow=mat("NO_HazardMetal", tx_("tx_nohazard", (210, 168, 40)), rough=0.5, metal=0.3),
        crane=mat("NO_CraneYellow2", tx_("tx_nocrane2", (214, 166, 36)), rough=0.5, metal=0.4),
        cast=mat("NO_CastConcrete", tx_("tx_nocast", (150, 148, 142))),
        plank=mat("NO_PlankWood", tx_("tx_noplankw", (140, 112, 76))),
        bin=mat("NO_BinMetal", tx_("tx_nobin", (50, 74, 60)), rough=0.6, metal=0.3),
        rebar=mat("NO_RebarRust", tx_("tx_norebar", (96, 60, 44)), rough=0.8),
        pole=mat("NO_PoleWood", tx_("tx_nopole", (78, 64, 50))),
        insul=mat("NO_Insulator", color=(150, 160, 150), rough=0.4),
        wire=mat("NO_Wire", color=(14, 14, 16), rough=0.8),
    )


def slab(b, x, y, z, w, d, h, a, m, top=None, bottom=None):
    """Box with a bottom face (anything you can see from below)."""
    b.box(x, y, z, w, d, h, a, m, top=top, us=1, vs=1)
    q = obb(x, y, a, w, d)[::-1]
    b.face([(px, py, z) for px, py in q], [(px, py) for px, py in q], bottom or m)


def wall_frame(x, y, a, w, d, side):
    """(p0, u, n, L) of box side `side` (0 = street front, local -y), n outward."""
    B = obb(x, y, a, w, d)
    p0, p1 = B[side], B[(side + 1) % 4]
    L = math.dist(p0, p1); u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    return p0, u, (u[1], -u[0]), L


def wpt(p0, u, n, s, o):
    return (p0[0] + u[0] * s + n[0] * o, p0[1] + u[1] * s + n[1] * o)


def graffiti_hd(name, base, W_=512, H_=144):
    """Whole-wall graffiti texture (one image per wall face, ~40 px per metre, crisp):
    stained concrete with formwork joints, bubble-letter pieces with outlines, highlights and
    drips, thin tags."""
    k_ = W_ / 256.0
    a = np.zeros((H_, W_, 3)); a[:] = base
    a += (R.random((H_, W_, 1)) - 0.5) * 12
    a[:, ::int(64 * k_)] *= 0.75; a[::int(40 * k_)] *= 0.85   # formwork joints
    a[int(H_ * 0.82):] *= 0.8                                   # dirt at the foot
    yy, xx = np.mgrid[0:H_, 0:W_]
    x = int(R.integers(4, 30) * k_)
    while x < W_ - 50 * k_:
        n = int(R.integers(3, 6)); lw = R.uniform(16, 26) * k_; cy = R.uniform(0.38, 0.6) * H_
        fill = np.array(AD_COLS[R.integers(len(AD_COLS))], float) * 0.85
        hi = np.minimum(fill + 70, 255); out = np.array((18, 18, 22), float)
        shape = np.zeros((H_, W_), bool)
        for k in range(n):                                     # chunky letters: overlapping fat ellipses
            ex = x + k * lw * 0.8 + lw / 2; ey = cy + R.uniform(-4, 4) * k_
            rx, ry = lw * R.uniform(0.45, 0.6), H_ * R.uniform(0.16, 0.26)
            shape |= ((xx - ex) / rx) ** 2 + ((yy - ey) / ry) ** 2 < 1
        grow = shape.copy(); o = int(2 * k_)
        for dx, dy in ((o, 0), (-o, 0), (0, o), (0, -o), (o, o), (-o, -o), (o, -o), (-o, o)):
            grow |= np.roll(np.roll(shape, dy, 0), dx, 1)
        a[grow] = out
        a[shape] = fill
        a[shape & ~np.roll(shape, int(3 * k_), 0)] = hi         # top highlight
        ys, xs = np.nonzero(shape)
        for _ in range(int(R.integers(2, 6))):                 # drips
            if len(xs) == 0: break
            i = int(R.integers(len(xs))); L = int(R.integers(4, 14) * k_)
            a[ys[i]:min(H_, ys[i] + L), xs[i]:xs[i] + max(1, int(k_))] = fill * 0.8
        x += int(n * lw * 0.8 + R.integers(14, 40) * k_)
    for _ in range(int(R.integers(3, 7))):                     # tags: thin scribbles
        y0, x0 = int(R.integers(H_ // 4, H_ - 8)), int(R.integers(0, W_ - 70)); c_ = AD_COLS[R.integers(len(AD_COLS))]
        for k in range(int(R.integers(18, 34) * k_)):
            yv = min(H_ - 1, max(0, y0 + int(4 * k_ * math.sin(k * 0.9 / k_ + x0))))
            a[yv:yv + max(1, int(k_)), min(W_ - 1, x0 + k)] = c_
    return mat(name, to_image(name, u8(a)))


def graffiti_wall(b, x, y, a, w, h, m, M):
    """Free-standing cast wall, graffiti on both faces (one image per face), concrete coping."""
    t = 0.4
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z)
    for sgn in (-1, 1):
        v = sgn * t / 2
        pts = [P(-w / 2, v, 0), P(w / 2, v, 0), P(w / 2, v, h), P(-w / 2, v, h)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        b.face(pts if sgn < 0 else pts[::-1], uvs if sgn < 0 else uvs[::-1], m)
    for sgn in (-1, 1):   # end caps
        u = sgn * w / 2
        pts = [P(u, -t / 2, 0), P(u, t / 2, 0), P(u, t / 2, h), P(u, -t / 2, h)]
        b.face(pts if sgn > 0 else pts[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], M["cast"])
    slab(b, x, y, h, w + 0.2, t + 0.2, 0.15, a, M["cast"])


def bin_(p, x, y, a, M):
    p.box(x, y, 0.15, 1.2, 0.8, 1.1, a, M["bin"], us=1, vs=1)
    lx, ly = rot(x, y, a, 0, 0.05); p.box(lx, ly, 1.25, 1.25, 0.9, 0.12, a, M["bin"], us=1, vs=1)


def roof_stuff(b, x, y, a, w, d, z, M, n):
    """Rooftop clutter on a coarse grid so pieces never overlap: tanks, AC units, vents, dishes, huts."""
    cells = [(u, v) for u in np.arange(-w / 2 + 2.2, w / 2 - 2.1, 3.4) for v in np.arange(-d / 2 + 2.2, d / 2 - 2.1, 3.4)]
    for k in R.permutation(len(cells))[:n]:
        u, v = cells[k]; cx, cy = rot(x, y, a, u, v); kind = R.choice(["tank", "ac", "ac", "vent", "dish", "hut"])
        if kind == "tank":
            for sx in (-0.7, 0.7):
                for sy in (-0.7, 0.7):
                    lx, ly = rot(cx, cy, a, sx, sy); b.box(lx, ly, z, 0.14, 0.14, 1.0, a, M["frame"], top=False, us=1, vs=1)
            slab(b, cx, cy, z + 1.0, 1.8, 1.8, 0.14, a, M["frame"])
            b.cyl(cx, cy, z + 1.14, 0.85, 1.6, M["rust"], segs=10)
        elif kind == "ac":
            b.box(cx, cy, z, 1.5, 0.9, 0.95, a, M["steel"], us=1, vs=1)
            b.cyl(cx, cy, z + 0.95, 0.34, 0.06, M["frame"], segs=10)
        elif kind == "vent":
            b.cyl(cx, cy, z, 0.28, 1.6, M["steel"], segs=8, cap=False)
            b.cyl(cx, cy, z + 1.6, 0.45, 0.25, M["steel"], segs=8, r_top=0.1)
        elif kind == "dish":    # satellite dish on a post, tilted to the sky
            b.cyl(cx, cy, z, 0.06, 1.2, M["frame"], segs=5)
            dx, dy = rot(cx, cy, a, 0, -0.15)
            b.cyl(dx, dy, z + 1.1, 0.12, 0.35, M["steel"], segs=8, r_top=0.6)
        else:
            slab(b, cx, cy, z, 2.4, 2.8, 2.5, a, M["cast"], top=M["roof"])
            dx, dy = rot(cx, cy, a, 0, -1.44)
            b.box(dx, dy, z, 0.9, 0.08, 2.05, a, M["steel"], top=False, us=1, vs=1)


def parapet(b, x, y, a, w, d, z, M, wall_m, hp=0.9, t=0.3):
    """Projecting cornice slab (with underside) and a parapet ring; returns the roof level."""
    slab(b, x, y, z, w + 0.5, d + 0.5, 0.35, a, wall_m, top=M["roof"])
    z += 0.35
    for s in (-1, 1):
        px, py = rot(x, y, a, 0, s * (d / 2 + 0.25 - t / 2)); b.box(px, py, z, w + 0.5, t, hp, a, wall_m, us=1, vs=1)
        px, py = rot(x, y, a, s * (w / 2 + 0.25 - t / 2), 0); b.box(px, py, z, t, d + 0.5 - 2 * t, hp, a, wall_m, us=1, vs=1)
    return z


def fire_escape(b, x, y, a, w, d, z0, nf, fh, M, side):
    """Steel fire escape on a side wall: landings with railings, zig-zag stair flights, drop ladder."""
    p0, u, n, L = wall_frame(x, y, a, w, d, side)
    if L < 7: return
    ang = math.atan2(u[1], u[0]); s0, s1 = L / 2 - 2.4, L / 2 + 2.4; dep = 1.2
    for f in range(1, nf):
        z = z0 + f * fh - 0.15
        cx, cy = wpt(p0, u, n, (s0 + s1) / 2, 0.2 + dep / 2)
        slab(b, cx, cy, z, s1 - s0, dep, 0.1, ang, M["frame"])
        for o in (0.2 + dep,):                                    # outer rail + posts
            q0, q1 = wpt(p0, u, n, s0, o), wpt(p0, u, n, s1, o)
            b.tube((*q0, z + 1.05), (*q1, z + 1.05), 0.03, M["frame"], segs=4)
            for s in np.linspace(s0, s1, 4):
                q = wpt(p0, u, n, s, o); b.tube((*q, z + 0.1), (*q, z + 1.05), 0.025, M["frame"], segs=4)
        for s in (s0, s1):                                        # end rails back to the wall
            q0, q1 = wpt(p0, u, n, s, 0.25), wpt(p0, u, n, s, 0.2 + dep)
            b.tube((*q0, z + 1.05), (*q1, z + 1.05), 0.03, M["frame"], segs=4)
        if f > 1:                                                 # stair flight up from the landing below
            lo, hi = (s0 + 0.3, s1 - 1.2) if f % 2 else (s1 - 0.3, s0 + 1.2)
            o = 0.2 + dep * 0.5
            for oo in (o - 0.35, o + 0.35):
                qa, qb = wpt(p0, u, n, lo, oo), wpt(p0, u, n, hi, oo)
                b.tube((*qa, z - fh + 0.1), (*qb, z), 0.04, M["frame"], segs=4)
    q = wpt(p0, u, n, s0 + 0.4, 0.2 + dep - 0.15)                 # drop ladder from the first landing
    zl = z0 + fh - 0.15
    for oo in (-0.2, 0.2):
        qa = (q[0] + u[0] * oo, q[1] + u[1] * oo); b.tube((*qa, zl - 2.2), (*qa, zl), 0.025, M["frame"], segs=4)


def squat(b, p, x, y, a, w, d, M, billboard=False):
    """2-4 storey concrete squat: kit walls, cornice + parapet, roof clutter, a fire escape or a scaffold."""
    m = M["squats"](); spec = kit.SPECS[m]
    nf = int(R.integers(2, 5)); h = nf * spec.storey
    b.box(x, y, 0, w, d, h, a, m, top=False)
    wall_m = M["cast"]
    z = parapet(b, x, y, a, w, d, h, M, wall_m)
    if billboard:   # billboard over the front half, clutter only behind it
        roof_billboard(b, x, y, a, w, d, z, M)
        roof_stuff(b, *rot(x, y, a, 0, d / 4), a, w, d / 2, z, M, 2)
    else:
        roof_stuff(b, x, y, a, w, d, z, M, int(R.integers(2, 5)))
    if spec.balcony is None and nf >= 2:
        if R.random() < 0.5:
            fire_escape(b, x, y, a, w, d, 0.0, nf, h / nf, M, int(R.choice([1, 3])))
        elif R.random() < 0.6:
            scaffold(p, x, y, a, w, d, h, M)
    for side in (1, 3):   # drainpipes
        p0, u, n, L = wall_frame(x, y, a, w, d, side)
        px, py = wpt(p0, u, n, 0.3, 0.22); b.cyl(px, py, 0, 0.08, h + 0.2, M["steel"], segs=6, cap=False)
    return z


def warehouse(b, p, x, y, a, w, d, M):
    """Tall single-storey shed: kit walls with clerestory windows, corrugated gable roof with
    overhang and underside, roller door with frame and hazard bollards on the street side."""
    m = M["wares"](); h = R.uniform(6.6, 9.0)
    b.box(x, y, 0, w, d, h, a, m, top=False)
    rise = R.uniform(1.4, 2.4); over = 0.5
    P = lambda u, v, zz: (*rot(x, y, a, u, v), zz)
    hw, hd = w / 2 + over, d / 2 + over; zr = h + rise
    eave_z = h - over * rise / (d / 2)
    for sgn in (-1, 1):   # roof planes: top + underside
        q = [P(-hw, sgn * hd, eave_z), P(hw, sgn * hd, eave_z), P(hw, 0, zr), P(-hw, 0, zr)]
        q = q if sgn < 0 else [q[1], q[0], q[3], q[2]]
        b.face(q, [(0, 0), (1, 0), (1, 1), (0, 1)], M["corr_roof"])
        b.face(q[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], M["corr_roof"])
    for sgn in (-1, 1):   # gable triangles in the end walls
        u = sgn * w / 2
        tri = [P(u, -d / 2, h), P(u, d / 2, h), P(u, 0, zr - 0.05)]
        b.face(tri if sgn > 0 else tri[::-1], [(0, 0), (1, 0), (0.5, 1)], M["gable"])
    for k in range(int(R.integers(1, 3))):   # ridge vents
        vx, vy = rot(x, y, a, R.uniform(-w / 2 + 2, w / 2 - 2), 0)
        b.box(vx, vy, zr - 0.3, 1.2, 1.2, 0.9, a, M["steel"], us=1, vs=1)
    # roller door: frame, corrugated shutter standing just proud of the wall, hazard bollards
    dw = min(5.0, w * 0.4); dh = min(4.2, h * 0.62); du = R.uniform(-w / 4, w / 4)
    p0, u_, n_, L = wall_frame(x, y, a, w, d, 0)
    s = w / 2 + du
    cx, cy = wpt(p0, u_, n_, s, 0.04); b.box(cx, cy, 0.0, dw, 0.12, dh, a, M["shutter"], us=1, vs=1)
    for e in (-1, 1):
        fx, fy = wpt(p0, u_, n_, s + e * (dw / 2 + 0.15), 0.12); b.box(fx, fy, 0, 0.3, 0.24, dh + 0.3, a, M["yellow"], us=1, vs=1)
        bx, by = wpt(p0, u_, n_, s + e * (dw / 2 + 0.6), 0.9); p.cyl(bx, by, 0, 0.16, 1.0, M["yellow"], segs=8)
    lx, ly = wpt(p0, u_, n_, s, 0.12); slab(b, lx, ly, dh, dw + 0.6, 0.24, 0.3, a, M["yellow"])
    du_d = R.choice([-1, 1]) * (w / 2 - 1.6)
    if R.random() < 0.6 and abs(du_d - du) > dw / 2 + 0.8 + 1.0:   # dumpster clear of the door and its bollards
        dx_, dy_ = rot(x, y, a, du_d, -d / 2 - 1.0); dumpster(p, dx_, dy_, a, M)
    lx, ly = wpt(p0, u_, n_, s, 0.5); slab(b, lx, ly, dh + 0.5, 0.8, 0.4, 0.25, a, M["steel"])
    b.box(lx, ly, dh + 0.42, 0.5, 0.2, 0.08, a, M["sodium"], top=False)        # lamp over the door
    return zr


def frame(b, p, x, y, a, w, d, M, hoards):
    """Unfinished concrete skeleton: columns, slabs with undersides, rebar sticking out, a stair
    core, graffiti hoarding round the site."""
    fl = int(R.integers(2, 5)); nx_ = max(2, int(w // 6) + 1); ny_ = 2
    cols = []
    for i in range(nx_):
        for j in range(ny_):
            u, v = -w / 2 + 0.5 + i * (w - 1.0) / (nx_ - 1), -d / 2 + 0.5 + j * (d - 1.0) / (ny_ - 1)
            cols.append((u, v))
    for k in range(fl):
        z0 = k * 3.2 + (0.0 if k == 0 else 0.0)
        for u, v in cols:
            cx, cy = rot(x, y, a, u, v)
            b.box(cx, cy, z0, 0.5, 0.5, 2.9, a, M["cast"], top=False, us=1, vs=1)
        slab(b, x, y, z0 + 2.9, w, d, 0.3, a, M["cast"], top=M["cast"] if k < fl - 1 else M["cast"])
    ztop = fl * 3.2
    for u, v in cols:   # last storey's columns only started: stubs with rebar
        cx, cy = rot(x, y, a, u, v)
        b.box(cx, cy, ztop, 0.5, 0.5, 0.6, a, M["cast"], top=M["cast"], us=1, vs=1)
        for dx, dy in ((-0.15, -0.15), (0.15, 0.15), (-0.15, 0.15), (0.15, -0.15)):
            rx, ry = rot(cx, cy, a, dx, dy)
            b.tube((rx, ry, ztop + 0.55), (rx + R.uniform(-0.2, 0.2), ry + R.uniform(-0.2, 0.2), ztop + R.uniform(1.4, 2.0)), 0.025, M["rebar"], segs=3)
    sx, sy = rot(x, y, a, w / 2 - 2.0, d / 2 - 2.6)   # stair core shaft
    b.box(sx, sy, 0, 3.0, 4.0, ztop + 0.6, a, M["cast"], top=M["cast"], us=1, vs=1)
    for e in (-1, 1):   # jersey barriers by the site entrance
        jx, jy = rot(x, y, a, e * 3.6, -d / 2 - 1.3); jersey(p, jx, jy, a + e * 0.08, M)
    o = 0.5   # hoarding round the site, just outside the columns, with gaps for the entrance
    hw, hd = w / 2 + o, d / 2 + o
    m = hoards[R.integers(len(hoards))]
    for (u0, v0, u1, v1) in ((-hw, -hd, -1.8, -hd), (1.8, -hd, hw, -hd), (hw, -hd, hw, hd), (hw, hd, -hw, hd), (-hw, hd, -hw, -hd)):
        L = math.hypot(u1 - u0, v1 - v0)
        if L < 0.5: continue
        q = [(*rot(x, y, a, u0, v0), 0), (*rot(x, y, a, u1, v1), 0), (*rot(x, y, a, u1, v1), 2.4), (*rot(x, y, a, u0, v0), 2.4)]
        b.face(q, [(0, 0), (L / 9.0, 0), (L / 9.0, 1), (0, 1)], m)
        for t in np.arange(0, L + 0.01, 3.0):   # hoarding posts
            pu, pv = u0 + (u1 - u0) * t / L, v0 + (v1 - v0) * t / L
            px, py = rot(x, y, a, pu, pv)
            p.box(px, py, 0, 0.12, 0.12, 2.5, a, M["frame"], top=False, us=1, vs=1)


def scaffold(p, x, y, a, w, d, h, M):
    """Pipe scaffold on the street front: standards, ledgers, plank decks with undersides, braces."""
    us = np.arange(-w / 2, w / 2 + 0.1, max(2.5, w / 6))
    for u in us:
        for v in (-d / 2 - 0.8, -d / 2 - 1.7):
            px, py = rot(x, y, a, u, v); p.cyl(px, py, 0, 0.04, h + 1.2, M["steel"], segs=5)
    for z in np.arange(2.0, h + 0.5, 2.0):
        px, py = rot(x, y, a, 0, -d / 2 - 1.25); slab(p, px, py, z, w, 1.0, 0.06, a, M["plank"])
        for v in (-d / 2 - 1.7,):
            q0, q1 = rot(x, y, a, -w / 2, v), rot(x, y, a, w / 2, v)
            p.tube((*q0, z + 1.0), (*q1, z + 1.0), 0.03, M["steel"], segs=4)
    for i in range(len(us) - 1):   # diagonal braces on the outer face
        q0, q1 = rot(x, y, a, us[i], -d / 2 - 1.75), rot(x, y, a, us[i + 1], -d / 2 - 1.75)
        p.tube((*q0, 0.2), (*q1, min(h, 6.0)), 0.03, M["steel"], segs=4)


def containers(b, x, y, a, w, d, M):
    """Shipping containers on a grid (no overlaps), some stacked two high, with door ends."""
    nu, nv = max(1, int((w - 2) // 6.6)), max(1, int((d - 2) // 3.0))
    for i in range(nu):
        for j in range(nv):
            if R.random() < 0.3: continue
            u, v = -w / 2 + 1 + 6.6 * i + 3.3, -d / 2 + 1 + 3.0 * j + 1.5
            for k in range(1 if R.random() < 0.55 else 2):
                cx, cy = rot(x, y, a, u + R.uniform(-0.15, 0.15), v)
                slab(b, cx, cy, 2.6 * k, 6.1, 2.44, 2.6, a, M["cont"][R.integers(len(M["cont"]))])


def roof_billboard(b, x, y, a, w, d, z, M):
    """Billboard on a steel frame on the roof, facing the street, with a lamp catwalk."""
    bw = min(w - 2, 10.0); bh = bw * 0.45
    cx, cy = rot(x, y, a, 0, -d / 2 + 1.6)
    for u in (-bw / 3, bw / 3):
        for v in (0.0, 1.2):
            lx, ly = rot(cx, cy, a, u, v); b.box(lx, ly, z, 0.2, 0.2, 2.2, a, M["frame"], top=False, us=1, vs=1)
    slab(b, cx, cy, z + 2.2, bw + 0.3, 0.5, bh + 0.3, a, M["frame"])
    fx, fy = rot(cx, cy, a, 0, -0.27)
    b.box(fx, fy, z + 2.35, bw, 0.06, bh, a, pick("wide"), top=False, us=bw, vs=bh)
    kx, ky = rot(cx, cy, a, 0, -0.75); slab(b, kx, ky, z + 2.0, bw, 0.6, 0.08, a, M["frame"])   # catwalk
    for u in np.linspace(-bw / 2 + 0.5, bw / 2 - 0.5, 3):                                       # lamps on arms
        lx, ly = rot(cx, cy, a, u, -0.9)
        b.box(lx, ly, z + 2.15, 0.35, 0.25, 0.2, a, M["sodium"], us=1, vs=1)


def crane(b, p, x, y, H, M, jib_a=0.0):
    """Lattice tower crane: mast of corner chords + zig-zag braces, slewing deck, cab, lattice jib,
    concrete counterweights, hook block on a cable."""
    m, s = M["crane"], 1.0
    seg = 3.0
    for k in range(int(H // seg)):
        z0, z1 = k * seg, (k + 1) * seg
        C = [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)]
        for i in range(4):
            p0, p1 = C[i], C[(i + 1) % 4]
            b.box(p0[0], p0[1], z0, 0.22, 0.22, seg, 0, m, top=False, us=1, vs=1)
            q0, q1 = (p0, p1) if k % 2 else (p1, p0)
            b.tube((*q0, z0), (*q1, z1), 0.06, m, segs=4)
    ca, sa = math.cos(jib_a), math.sin(jib_a)
    J = lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z)
    slab(b, x, y, H, 3.0, 3.0, 0.5, jib_a, M["steel"])                    # slewing deck
    cx, cy = J(1.2, 1.9, 0)[:2]; slab(b, cx, cy, H - 0.2, 2.0, 1.6, 2.2, jib_a, M["steel"])   # cab
    b.box(*J(1.2, 1.1, 0)[:2], H + 0.5, 1.6, 0.06, 1.1, jib_a, M["sodium"], top=False)  # lit cab window
    # jib (+u) and counter-jib (-u): triangular lattice
    for u0, u1, hz in ((1.5, 40.0, 2.0), (-12.0, -1.5, 1.4)):
        for v in (-0.8, 0.8):
            b.tube(J(u0, v, H + 0.5), J(u1, v, H + 0.5), 0.09, m, segs=4)
        b.tube(J(u0, 0, H + 0.5 + hz), J(u1, 0, H + 0.5 + hz * 0.4), 0.09, m, segs=4)
        n = int(abs(u1 - u0) // 2.5)
        for i in range(n):
            ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            za = H + 0.5 + hz * (1 - 0.6 * (ua - u0) / (u1 - u0)); zb = H + 0.5 + hz * (1 - 0.6 * (ub - u0) / (u1 - u0))
            for v in (-0.8, 0.8):
                b.tube(J(ua, v, H + 0.5), J(ub, 0, zb), 0.05, m, segs=3)
    b.cyl(x, y, H + 0.5, 0.4, 6.0, m, segs=6, r_top=0.15)                   # tower head
    for k in range(3):                                                       # counterweights
        cx, cy = J(-11.0 + k * 1.3, 0, 0)[:2]; slab(b, cx, cy, H - 2.2, 1.1, 2.6, 2.6, jib_a, M["cast"])
    hx, hy = J(26.0, 0, 0)[:2]
    p.tube((hx, hy, H + 0.4), (hx, hy, H - 20), 0.04, M["steel"], segs=3)
    slab(p, hx, hy, H - 21.2, 0.7, 0.5, 1.2, jib_a, M["yellow"])


def bench(p, x, y, a, M, z=0.35):
    """Concrete legs, wooden slat seat."""
    for u in (-0.75, 0.75):
        lx, ly = rot(x, y, a, u, 0); p.box(lx, ly, z, 0.25, 0.5, 0.42, a, M["cast"], top=False, us=1, vs=1)
    slab(p, x, y, z + 0.42, 2.0, 0.55, 0.08, a, M["plank"])


def floodlight(p, x, y, face, M, h=10.0):
    """Mast with a bracket and a lamp head aimed at the plaza."""
    p.cyl(x, y, 0.35, 0.16, h, M["steel"], segs=8, r_top=0.1)
    hx, hy = x + 0.6 * math.cos(face), y + 0.6 * math.sin(face)
    p.tube((x, y, h), (hx, hy, h + 0.1), 0.05, M["steel"], segs=4)
    slab(p, hx, hy, h - 0.2, 0.9, 0.5, 0.45, face + math.pi / 2, M["frame"])
    lx, ly = x + 0.88 * math.cos(face), y + 0.88 * math.sin(face)
    p.box(lx, ly, h - 0.15, 0.7, 0.06, 0.35, face + math.pi / 2, M["sodium"], top=False, us=1, vs=1)


def jersey(p, x, y, a, M):
    """Concrete jersey barrier: wide foot, sloped sides."""
    p.box(x, y, 0.15, 2.4, 0.6, 0.3, a, M["cast"], top=False, us=1, vs=1)
    p.box(x, y, 0.45, 2.4, 0.6, 0.55, a, M["cast"], top=M["cast"], inset=0.18, us=1, vs=1)


def dumpster(p, x, y, a, M):
    p.box(x, y, 0.15, 1.9, 1.2, 1.1, a, M["bin"], us=1, vs=1)
    lx, ly = rot(x, y, a, 0, 0.1); p.box(lx, ly, 1.25, 1.95, 1.0, 0.1, a, M["bin"], us=1, vs=1)
    for e in (-0.95, 0.95):
        q = rot(x, y, a, e, 0); p.box(*q, 0.75, 0.1, 0.9, 0.1, a, M["steel"], us=1, vs=1)   # side handles


def utility_poles(p, blocks, slots, excl, M, every=26.0):
    """Wooden poles with cross arms along the side streets, three sagging wires pole to pole."""
    fps = [obb(x, y, a, w + 1.0, d + 1.0) for x, y, a, w, d, _ in slots]
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            L = math.dist(A, B)
            if rank < 1 or L < 30: continue
            u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L); n = (-u[1], u[0])
            heads = []
            for t in np.arange(14.0, L - 8, every):
                q = (A[0] + u[0] * t + n[0] * 0.8, A[1] + u[1] * t + n[1] * 0.8)
                if excl.hit(q, 3) or any(pip(q, fp) for fp in fps) or dedge(q, POLY["new_otso"]) < 2:
                    heads.append(None); continue
                p.cyl(*q, 0.0, 0.15, 8.6, M["pole"], segs=7, r_top=0.11)
                arm = [(q[0] + n[0] * e, q[1] + n[1] * e) for e in (-0.8, 0.0, 0.8)]
                c_ = ((arm[0][0] + arm[2][0]) / 2, (arm[0][1] + arm[2][1]) / 2)
                p.box(*c_, 7.9, 0.12, 1.9, 0.14, math.atan2(u[1], u[0]), M["pole"], us=1, vs=1)
                for e in arm:
                    p.cyl(*e, 8.04, 0.05, 0.16, M["insul"], segs=5)
                if R.random() < 0.3:   # transformer can
                    tq = (q[0] - n[0] * 0.45, q[1] - n[1] * 0.45); p.cyl(*tq, 6.0, 0.32, 1.1, M["steel"], segs=8)
                heads.append(arm)
            for h0, h1 in zip(heads[:-1], heads[1:]):
                if h0 is None or h1 is None: continue
                for e0, e1 in zip(h0, h1):
                    m_ = ((e0[0] + e1[0]) / 2, (e0[1] + e1[1]) / 2, 7.6)
                    p.tube((*e0, 8.2), m_, 0.02, M["wire"], segs=3); p.tube(m_, (*e1, 8.2), 0.02, M["wire"], segs=3)


def build():
    name = "new_otso"
    c = zone_coll(name); ground(name, c, mat("NO_Asphalt", plain("tx_noasph", (52, 52, 56), 24, speck=((90, 90, 90), 0.05))))
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ax, ay = W(*ARENA); skx, sky = W(*SKATE); yx, yy = W(*YARD)
    walls = Picker([graffiti_mat("NO_Graffiti0", (120, 116, 110)), graffiti_mat("NO_Graffiti1", (140, 96, 80)),
                    graffiti_mat("NO_Graffiti2", (96, 104, 110)), mat("NO_Corrugated", plain("tx_nocorr", (100, 110, 116), 14, "v", step=2)),
                    mat("NO_RustSheet", plain("tx_norust", (132, 84, 60), 30, "v", step=3)),
                    fac_mat("NO_Concrete", (130, 128, 122), (50, 50, 56), noise=36)])
    tags = [graffiti_mat("NO_Graffiti3", (150, 150, 146)), graffiti_mat("NO_Graffiti4", (70, 72, 80))]
    concrete = mat("NO_RawConcrete", plain("tx_noraw", (140, 138, 132), 30))
    dome = mat("NO_Dome", plain("tx_nodome", (40, 42, 54), 12, "hv", step=6, line_c=(120, 60, 100)), rough=0.3, metal=0.3)
    cont = [mat(f"NO_Container{i}", plain(f"tx_nocont{i}", col, 16, "v", step=2)) for i, col in
            enumerate([(170, 60, 50), (50, 90, 140), (60, 120, 80), (190, 140, 50), (120, 120, 126)])]
    crane_m = mat("NO_CraneYellow", plain("tx_nocrane", (220, 170, 40), 10, "hv", step=4, line_c=(60, 50, 20)))
    plank = mat("NO_Plank", plain("tx_noplank", (150, 120, 80), 20, "v", step=4))
    sodium = mat("NO_Sodium", color=(255, 150, 60), emit_color=(255, 150, 60), emit=2.0)
    fire = mat("NO_Fire", color=(255, 120, 30), emit_color=(255, 110, 30), emit=3.0)
    tarp = [mat("NO_TarpBlue", plain("tx_notarpb", (50, 80, 150), 14)), mat("NO_TarpOrange", plain("tx_notarpo", (200, 110, 40), 14)),
            mat("NO_TarpGreen", plain("tx_notarpg", (70, 120, 70), 14))]
    excl = Excl([(ax, ay, 84), (skx, sky, 32), (yx, yy, 25)])
    blocks, slots = lay_out(name, dict(block=4000, widths=[16, 11, 8], jitter=0.45, width=(12, 30), depth=(10, 20),
                                       gap=(3, 10), setback=2), excl)
    sidewalks(p, blocks, lot_mat("NO_Lot"))
    slots += infill(blocks, slots, excl, 45)
    # ---- new look (pear 2026-12-20): kit walls, solid props. Everything below may use R freely.
    M = materials(cont, sodium)
    walls_hd = [graffiti_hd(f"NO_GraffitiWall{i}", base, 512, 144) for i, base in
                enumerate([(132, 130, 124), (118, 110, 104), (104, 110, 116), (140, 136, 128)])]
    hoard_hd = [graffiti_hd(f"NO_GraffitiHoard{i}", base, 512, 120) for i, base in enumerate([(70, 74, 64), (60, 62, 70)])]
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["warehouse", "warehouse", "frame", "block", "block", "containers", "wall"])
        if kind == "warehouse":
            warehouse(b, p, x, y, a, w, d, M)
        elif kind == "frame":
            frame(b, p, x, y, a, w, d, M, hoard_hd)
        elif kind == "block":
            squat(b, p, x, y, a, w, d, M, billboard=rank <= 1 and R.random() < 0.6)
        elif kind == "containers":
            containers(b, x, y, a, w, d, M)
        else:   # empty lot behind a free-standing graffiti wall, bins and pallets
            gw_ = min(w, 14.0); fx, fy = rot(x, y, a, 0, -d / 2 + 0.5)
            graffiti_wall(b, fx, fy, a, gw_, R.uniform(2.6, 3.4), walls_hd[R.integers(len(walls_hd))], M)
            for k in range(int(R.integers(1, 4))):
                bx, by = rot(x, y, a, R.uniform(-gw_ / 2 + 1, gw_ / 2 - 1), -d / 2 + 1.6 + k * 0.1)
                bin_(p, bx, by, a + R.uniform(-0.3, 0.3), M)
    utility_poles(p, blocks, slots, excl, M)
    # sodium lamps, sparse: dark gaps between orange pools of light
    street_lamps(p, blocks, sodium, every=34, max_rank=1)
    for k, (px_, py_) in enumerate(CRANES):   # tower cranes over the building sites (only tall things here)
        crane(b, p, *W(px_, py_), 48, M, jib_a=(0.3, 2.6)[k])
    # --- arena: wide plaza, moat ring, low dome, glowing band, four causeways, community banners
    p.cyl(ax, ay, 0, 80, 0.35, M_paving, segs=32, us=8, vs=8)
    p.cyl(ax, ay, 0, 69, 0.55, M_water, segs=32, us=10, vs=10)
    p.cyl(ax, ay, 0, 58, 1.2, M_stone, segs=32, us=8, vs=8, top_m=M_paving)
    b.cyl(ax, ay, 1.2, 47, 6, dome, segs=24, us=8, vs=6)
    b.cyl(ax, ay, 7.2, 47.5, 1.0, M_neon["pink"], segs=24, cap=False)
    b.sphere(ax, ay, 8.2, 47, dome, segs=24, rings=6, hemi=True, scale=(1, 1, 0.55))
    b.cyl(ax, ay, 34, 6, 2, M_neon["mint"], segs=12)
    hologram(p, ax, ay, 37.5, 34, "idol", a=0.3)      # giant idol projected above the arena
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        bx, by = ax + 63.5 * math.cos(a), ay + 63.5 * math.sin(a)
        p.box(bx, by, 0, 16, 10, 1.3, a, M_stone, top=M_paving, us=4, vs=2)
        gx, gy = ax + 47.5 * math.cos(a), ay + 47.5 * math.sin(a)
        b.box(gx, gy, 1.2, 3, 10, 6, a, M_neon["warm"])   # glowing gate
        sx, sy = ax + 53 * math.cos(a + 0.4), ay + 53 * math.sin(a + 0.4)   # big screens facing the plaza, on steel legs
        panel(b, sx, sy, 2.0, a + 0.4 + math.pi / 2, 12, 6, pick("wide"), depth=0.6)
        for e in (-4.0, 4.0):
            lx, ly = rot(sx, sy, a + 0.4 + math.pi / 2, e, 0.8); b.box(lx, ly, 1.2, 0.3, 0.3, 4.0, a + 0.4, M["frame"], us=1, vs=1)
    for i in range(12):   # banner poles: one colour per community
        a = 2 * math.pi * i / 12; bx, by = ax + 77 * math.cos(a), ay + 77 * math.sin(a)
        p.cyl(bx, by, 0.35, 0.15, 10, M["steel"], segs=8)
        fx, fy = bx + 1.25 * math.cos(a + math.pi / 2), by + 1.25 * math.sin(a + math.pi / 2)   # banner hangs beside the pole
        p.box(fx, fy, 5.0, 2.2, 0.08, 4.5, a + math.pi / 2, M_neon[["pink", "mint", "lav", "warm"][i % 4]])
        for z in (5.0 + 4.5, 5.0 + 0.05):
            q0 = (bx, by, z); q1 = (fx + 1.1 * math.cos(a + math.pi / 2), fy + 1.1 * math.sin(a + math.pi / 2), z)
            p.tube(q0, q1, 0.04, M["steel"], segs=4)
    # --- skate plaza: concrete pad, quarter pipes, funbox, rails, graffiti walls, floodlights
    sk = mat("NO_SkateConcrete", plain("tx_noskate", (150, 148, 142), 14, "hv", step=16, line_c=(120, 118, 112)))
    p.cyl(skx, sky, 0, 30, 0.35, sk, segs=16, us=8, vs=8)
    sa = math.radians(20)
    for k, (du, dv) in enumerate([(-14, 0), (14, 0), (0, 15), (0, -15)]):
        qx, qy = rot(skx, sky, sa, du, dv)   # ramps rise away from the centre
        quarter_pipe(b, qx, qy, sa + math.atan2(dv, du) - math.pi / 2, 10 if k < 2 else 7, 2.4, sk, M["steel"])
    b.box(skx, sky, 0.35, 6, 3, 0.8, sa, sk, top=sk, inset=0.6)                    # funbox
    for s_ in (-1, 1):   # round handrails on posts
        q0, q1 = rot(skx, sky, sa, -3.5, s_ * 6), rot(skx, sky, sa, 3.5, s_ * 6)
        p.tube((*q0, 0.85), (*q1, 0.85), 0.05, M["steel"], segs=6)
        for u in (-3.2, 0.0, 3.2):
            q = rot(skx, sky, sa, u, s_ * 6); p.cyl(*q, 0.35, 0.04, 0.5, M["steel"], segs=5)
    for u, v, r_ in ((-6.5, 9.0, 0.3), (6.5, -9.0, 0.3), (8.0, 8.5, -0.5)):   # concrete ledges with steel coping
        lx, ly = rot(skx, sky, sa, u, v)
        p.box(lx, ly, 0.35, 5.0, 0.9, 0.5, sa + r_, sk, top=sk, us=1, vs=1)
        e0, e1 = rot(lx, ly, sa + r_, -2.5, -0.45), rot(lx, ly, sa + r_, 2.5, -0.45)
        p.tube((*e0, 0.85), (*e1, 0.85), 0.04, M["steel"], segs=4)
    for k in range(5):   # graffiti walls ring the plaza (one crisp piece per face)
        ga = sa + 0.5 + k * 1.15; wx, wy = skx + 27 * math.cos(ga), sky + 27 * math.sin(ga)
        graffiti_wall(b, wx, wy, ga + math.pi / 2, 12, 3.2, walls_hd[k % len(walls_hd)], M)
    for k in range(4):   # benches and bins between the walls
        ga = sa + 0.5 + (k + 0.5) * 1.15; bx, by = skx + 25.5 * math.cos(ga), sky + 25.5 * math.sin(ga)
        bench(p, bx, by, ga + math.pi / 2, M)
        if k % 2 == 0:
            bin_(p, *rot(bx, by, ga + math.pi / 2, 2.2, 0), ga + math.pi / 2, M)
    for k in range(4):   # floodlight masts on the edge
        fa = sa + math.pi / 4 + k * math.pi / 2; fx, fy = skx + 29 * math.cos(fa), sky + 29 * math.sin(fa)
        floodlight(p, fx, fy, fa + math.pi, M)
    # --- gathering yard: fire barrels, tarps on poles, crates, a container stage
    p.cyl(yx, yy, 0, 23, 0.35, lot_mat("NO_Yard"), segs=14, us=8, vs=8)
    for k in range(6):
        ba = k * 2 * math.pi / 6 + 0.3; r = R.uniform(6, 14); bx, by = yx + r * math.cos(ba), yy + r * math.sin(ba)
        p.cyl(bx, by, 0.35, 0.45, 1.0, cont[0], segs=6, cap=False)
        p.cyl(bx, by, 1.35, 0.4, 0.9, fire, segs=4, r_top=0)
    for k in range(4):
        ta = k * math.pi / 2 + 0.8; tx, ty = yx + 17 * math.cos(ta), yy + 17 * math.sin(ta)
        p.box(tx, ty, 0.35, 0.15, 0.15, 3.2, 0, M_metal, top=False)
        p.cyl(tx, ty, 2.2, 4.0, 1.4, tarp[k % 3], segs=4, r_top=0, phase=ta)
    for k in range(2):   # containers as a stage at the back of the yard
        sx, sy = rot(yx, yy, 0.4, (k - 0.5) * 6.3, 9)
        slab(b, sx, sy, 0.35, 6.1, 2.4, 2.6, 0.4, cont[1 + k])
    for k in range(5):   # crates and pallets
        ca_ = R.uniform(0, 2 * math.pi); r = R.uniform(4, 16); cx_, cy_ = yx + r * math.cos(ca_), yy + r * math.sin(ca_)
        p.box(cx_, cy_, 0.35, 1.2, 1.0, 0.15, ca_, M["plank"], us=1, vs=1)
        if k % 2: p.box(cx_, cy_, 0.5, 0.9, 0.9, 0.8, ca_ + 0.2, M["plank"], us=1, vs=1)
    for k in range(3):
        ba = 0.9 + k * 2.1; bench(p, yx + 9 * math.cos(ba), yy + 9 * math.sin(ba), ba + math.pi / 2, M, z=0.35)
    for e in (-6.4, 6.4):   # light truss over the stage on two posts
        qx, qy = rot(yx, yy, 0.4, e, 9.0 - 1.4); p.box(qx, qy, 0.35, 0.18, 0.18, 4.2, 0.4, M["frame"], top=False, us=1, vs=1)
    sx, sy = rot(yx, yy, 0.4, 0, 9.0 - 1.4); slab(p, sx, sy, 4.55, 13.2, 0.3, 0.3, 0.4, M["frame"])
    for e in (-4.5, -1.5, 1.5, 4.5):
        qx, qy = rot(yx, yy, 0.4, e, 9.0 - 1.4); slab(p, qx, qy, 4.2, 0.4, 0.4, 0.35, 0.4, sodium)
    b.finish(c); p.finish(c)
