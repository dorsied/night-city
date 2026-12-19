"""District: new_otso. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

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
    b.face([P(w / 2, h + 1.2, 0), P(-w / 2, h + 1.2, 0), P(-w / 2, h + 1.2, h), P(w / 2, h + 1.2, h)], [(0, 0), (w / 4, 0), (w / 4, h / 4), (0, h / 4)], m)
    for s in (-1, 1):
        side = [P(s * w / 2, v, z) for v, z in prof] + [P(s * w / 2, h + 1.2, h), P(s * w / 2, h + 1.2, 0)]
        b.face(side if s > 0 else side[::-1], [(q[0] / 4, q[2] / 4) for q in side], m)


def scaffold(p, x, y, a, w, d, h, m, plank):
    """Pipe scaffold on the street front of a building."""
    for u in np.arange(-w / 2, w / 2 + 0.1, max(3.0, w / 6)):
        px, py = rot(x, y, a, u, -d / 2 - 1.1); p.box(px, py, 0, 0.12, 0.12, h + 1, a, m, top=False)
    for z in np.arange(3.0, h + 0.5, 3.0):
        px, py = rot(x, y, a, 0, -d / 2 - 0.7); p.box(px, py, z, w, 1.0, 0.1, a, plank)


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
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["warehouse", "warehouse", "frame", "block", "containers", "wall"])
        if kind == "warehouse":
            h = R.uniform(5, 9); b.box(x, y, 0, w, d, h, a, walls(), top=False, us=8, vs=8)
            gable(b, x, y, a, w, d, h, R.uniform(1.2, 2.5), M_metal)
            dx, dy = rot(x, y, a, R.uniform(-w / 4, w / 4), -d / 2 - 0.1)
            b.box(dx, dy, 0, 5, 0.3, 4.2, a, cont[4], us=2, vs=2)   # roller door
            top = h
        elif kind == "frame":   # unfinished concrete skeleton, never above 4 floors
            fl = int(R.integers(2, 5)); nx_, ny_ = max(2, int(w // 8)), 2
            for i in range(nx_):
                for j in range(ny_):
                    cx_, cy_ = rot(x, y, a, -w / 2 + 0.3 + i * (w - 0.6) / (nx_ - 1), -d / 2 + 0.3 + j * (d - 0.6) / (ny_ - 1))
                    b.box(cx_, cy_, 0, 0.5, 0.5, fl * 3.2, a, concrete, top=False, us=2, vs=4)
            for k in range(1, fl + 1):
                b.box(x, y, k * 3.2 - 0.3, w, d, 0.3, a, concrete, top=concrete, us=4, vs=1)
            b.box(x, y, 0, w, d, 2.6, a, walls(), top=False, us=8, vs=8)   # graffiti hoarding
            top = 0
        elif kind == "block":   # 2-3 storey squat, half of them under repair
            h = R.uniform(7, 12); b.box(x, y, 0, w, d, h, a, walls(), top=M_roof, us=12, vs=12); top = h
            if R.random() < 0.5: scaffold(p, x, y, a, w, d, h, M_metal, plank)
            else: roof_clutter(b, x, y, a, w, d, h, concrete)
        elif kind == "containers":
            for k in range(int(R.integers(3, 8))):
                cx_, cy_ = rot(x, y, a, R.uniform(-w / 2 + 3, w / 2 - 3), R.uniform(-d / 2 + 1.5, d / 2 - 1.5))
                b.box(cx_, cy_, 2.6 * int(R.integers(0, 2)), 6.1, 2.4, 2.6, a + R.choice([0, math.pi / 2]), cont[R.integers(len(cont))], us=2, vs=2.6)
            top = 0
        else:   # empty lot behind a free-standing graffiti wall
            fx, fy = rot(x, y, a, 0, -d / 2 + 0.5); b.box(fx, fy, 0, w, 0.4, R.uniform(2.5, 3.5), a, tags[R.integers(2)], us=8, vs=8)
            top = 0
        if rank <= 1 and top > 6: street_ad(b, x, y, a, w, d, top + 6, 0.3, z_max=12)
    # sodium lamps, sparse: dark gaps between orange pools of light
    street_lamps(p, blocks, sodium, every=34, max_rank=1)
    for (px_, py_) in CRANES:   # tower cranes over the building sites (only tall things here)
        cxp, cyp = W(px_, py_); H = 48
        b.box(cxp, cyp, 0, 2, 2, H, 0, crane_m, us=2, vs=2)
        b.box(cxp + 14, cyp, H, 40, 1.6, 1.6, 0, crane_m, us=2, vs=2); b.box(cxp - 9, cyp, H - 2, 6, 3, 3, 0, concrete)
        b.box(cxp + 1.5, cyp, H + 1.6, 3, 3, 2.5, 0, sodium)
        p.tube((cxp + 24, cyp, H), (cxp + 24, cyp, H - 22), 0.05, M_metal, segs=3)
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
        sx, sy = ax + 53 * math.cos(a + 0.4), ay + 53 * math.sin(a + 0.4)   # big screens facing the plaza
        panel(b, sx, sy, 2.0, a + 0.4 + math.pi / 2, 12, 6, pick("wide"), depth=0.6)
    for i in range(12):   # banner poles: one colour per community
        a = 2 * math.pi * i / 12; bx, by = ax + 77 * math.cos(a), ay + 77 * math.sin(a)
        p.box(bx, by, 0, 0.3, 0.3, 10, 0, M_metal, top=False)
        p.box(bx, by, 5.5, 0.1, 2.2, 4.5, a, M_neon[["pink", "mint", "lav", "warm"][i % 4]])
    # --- skate plaza: concrete pad, quarter pipes, funbox, rails, graffiti walls, floodlights
    sk = mat("NO_SkateConcrete", plain("tx_noskate", (150, 148, 142), 14, "hv", step=16, line_c=(120, 118, 112)))
    p.cyl(skx, sky, 0, 30, 0.35, sk, segs=16, us=8, vs=8)
    sa = math.radians(20)
    for k, (du, dv) in enumerate([(-14, 0), (14, 0), (0, 15), (0, -15)]):
        qx, qy = rot(skx, sky, sa, du, dv)   # ramps rise away from the centre
        quarter_pipe(b, qx, qy, sa + math.atan2(dv, du) - math.pi / 2, 10 if k < 2 else 7, 2.4, sk, M_metal)
    b.box(skx, sky, 0.35, 6, 3, 0.8, sa, sk, top=sk, inset=0.6)                    # funbox
    for s in (-1, 1):
        rx, ry = rot(skx, sky, sa, 0, s * 6); p.box(rx, ry, 0.35, 7, 0.12, 0.55, sa, M_metal)   # rails
    for k in range(5):   # graffiti walls ring the plaza
        ga = sa + 0.5 + k * 1.15; wx, wy = skx + 27 * math.cos(ga), sky + 27 * math.sin(ga)
        b.box(wx, wy, 0.35, 12, 0.5, 3.2, ga + math.pi / 2, tags[k % 2], us=8, vs=8)
    for s in (-1, 1):
        fx, fy = rot(skx, sky, sa, s * 24, s * 10); lamp(p, fx, fy, sodium, h=9)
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
        b.box(sx, sy, 0.35, 6.1, 2.4, 2.6, 0.4, cont[1 + k], us=2, vs=2.6)
    sx, sy = rot(yx, yy, 0.4, 0, 9); p.box(sx, sy, 2.95, 13, 0.15, 0.15, 0.4, sodium)   # light bar over the stage
    b.finish(c); p.finish(c)
