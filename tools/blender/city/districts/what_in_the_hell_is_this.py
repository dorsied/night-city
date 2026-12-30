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

_TR = np.random.default_rng(1618)   # own stream: never shifts the street layout (core.R)


def ptex(name, col, noise=8, **kw):
    """Plain-colour material with a tiny noise texture, so city_look.gd maps it to a
    PBR scan by the keyword in its name (Metal, Rock, Stone, Wood, Garage, ...)."""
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


def side_face(b, x, y, a, u0, u1, v, z0, z1, m, out):
    """Wall-parallel quad at local v (from u0 to u1), facing local -y (out=-1) or +y."""
    qf(b, [(*rot(x, y, a, u0, v), z0), (*rot(x, y, a, u1, v), z0), (*rot(x, y, a, u1, v), z1), (*rot(x, y, a, u0, v), z1)], m,
       np.array((*rot(0, 0, a, 0, out), 0.0)))


def wall_run(p, x, y, a, u0, u1, v, h, th, M, cap=0.7):
    """Compound wall from u0 to u1 at local v: wall body (no end faces: posts cover them)
    and a projecting coping with a closed underside."""
    if u1 - u0 < 0.05: return
    cx, cy = rot(x, y, a, (u0 + u1) / 2, v)
    solid(p, cx, cy, 0, u1 - u0, th, h, a, M["wall"], top=False, bottom=False, sides=(0, 2))
    solid(p, cx, cy, h, u1 - u0, cap, 0.14, a, M["coping"], sides=(0, 2))


def ac_unit(b, x, y, z, a, M):
    solid(b, x, y, z, 1.0, 0.75, 0.8, a, M["ac"], bottom=False)
    b.cyl(x, y, z + 0.8, 0.28, 0.06, M["grille"], segs=8)


def car(p, x, y, a, M):
    """Black saloon: body, glass cabin, four wheels."""
    solid(p, x, y, 0.45, 4.8, 1.9, 0.6, a, M["car"], top=M["car"])
    solid(p, *rot(x, y, a, -0.2, 0), 1.05, 2.8, 1.7, 0.55, a, M["carglass"], top=M["car"], bottom=False)
    for su in (-1, 1):
        for sv in (-1, 1):
            q = rot(x, y, a, su * 1.5, sv * 0.86)
            p.tube((*rot(q[0], q[1], a, 0, -0.12), 0.38), (*rot(q[0], q[1], a, 0, 0.12), 0.38), 0.36, M["tyre"], segs=8)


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
    car_m = mat("WH_Car", color=(14, 14, 18), rough=0.2, metal=0.7)
    bar_r = mat("WH_BarrierRed", color=(190, 40, 40), rough=0.5); bar_w = mat("WH_BarrierWhite", color=(220, 220, 225), rough=0.5)
    blocks, slots = lay_out(name, dict(block=6500, widths=[14, 10], jitter=0.35, width=(19, 27), depth=(19, 26),
                                       gap=(6, 10), setback=7), Excl())
    sidewalks(p, blocks, lawn)
    # ^ everything above draws from core.R in the same order as before, so the street
    # layout stays put. Facade kit specs: villas with floor-to-ceiling glass, brick and
    # plaster variants; towers as dark ribbon-glazed curtain walls on a glazed podium.
    VS = [dict(wall=(58, 58, 62), wall_set="concrete_wall", bay=3.6, win=(0.08, 0.12, 0.92, 0.9)),
          dict(wall=(40, 40, 44), wall_set="concrete_panels", bay=4.0, win=(0.05, 0.1, 0.95, 0.9)),
          dict(wall=(112, 106, 98), wall_set="brick", bay=3.0, win=(0.2, 0.25, 0.8, 0.85), band=(70, 66, 62)),
          dict(wall=(80, 66, 54), wall_set="plaster", bay=3.2, win=(0.25, 0.2, 0.75, 0.86), arch=True),
          dict(wall=(146, 146, 148), wall_set="concrete_wall", bay=2.0, ribbon=True, win=(0.03, 0.2, 0.97, 0.9))]
    for m_, kw in zip(villas.m, VS):
        kit.register(m_, kit.Spec(glass=(22, 24, 30), storey=3.6, lit=0.45, **kw))
    kit.register(glass, kit.Spec(wall=(30, 31, 38), glass=(16, 18, 24), storey=3.8, bay=1.6, ribbon=True, win=(0.03, 0.12, 0.97, 0.92),
                                 band=(70, 74, 84), wall_set="concrete_panels", lit=0.2))
    kit.register(glass2, kit.Spec(wall=(40, 36, 34), glass=(18, 18, 22), storey=3.8, bay=2.0, ribbon=True, win=(0.03, 0.1, 0.97, 0.9),
                                  band=(96, 80, 60), wall_set="concrete_panels", lit=0.2))
    podium = kit.register(mat("WH_PodiumPanel", color=(64, 62, 66)),
                          kit.Spec(wall=(64, 62, 66), storey=4.5, bay=2.4, ribbon=True, win=(0.03, 0.08, 0.97, 0.9),
                                   wall_set="concrete_panels", lit=0.7))
    gh_spec = kit.register(mat("WH_GatehousePanel", color=(64, 62, 66)),
                           kit.Spec(wall=(64, 62, 66), storey=3.6, bay=2.2, win=(0.15, 0.3, 0.85, 0.8), wall_set="concrete_wall", lit=0.9))
    M = dict(wall=ptex("WH_CompoundRock", (50, 49, 54), 6), coping=ptex("WH_CopingStone", (84, 82, 86), 6),
             slab=ptex("WH_SlabRock", (70, 68, 72), 6), annex=ptex("WH_AnnexRock", (60, 58, 62), 6),
             gdoor=ptex("WH_GarageDoor", (44, 44, 50), 6), gate=ptex("WH_GateMetal", (34, 34, 38), 4),
             rail=mat("WH_RailGlass", color=(30, 36, 44), rough=0.1, metal=0.2), ac=ptex("WH_ACMetal", (120, 122, 126), 6),
             grille=ptex("WH_GrilleMetal", (30, 30, 34), 4), car=car_m, carglass=mat("WH_CarGlass", color=(8, 10, 14), rough=0.05),
             tyre=mat("WH_Tyre", color=(12, 12, 12), rough=0.9), crown=ptex("WH_CrownMetal", (40, 42, 48), 4),
             pad=ptex("WH_HelipadStone", (74, 74, 78), 6), post=ptex("WH_PostStone", (72, 70, 74), 6),
             cabin=ptex("WH_CabinMetal", (36, 36, 40), 4), bollard=ptex("WH_BollardMetal", (40, 40, 44), 4),
             pool_edge=ptex("WH_PoolStone", (180, 176, 168), 6), lamp=ptex("WH_LampMetal", (48, 48, 54), 4))

    # the two towers take the biggest lots on main streets (falls back to any lot)
    order = sorted(range(len(slots)), key=lambda i: (slots[i][5] > 1, -slots[i][3] * slots[i][4]))
    big = set(order[:2])
    fps = [obb(x, y, a, w, d) for (x, y, a, w, d, rank) in slots]
    def gap(i):   # distance from lot i to its nearest neighbour lot
        g = 99.0
        for j, fq in enumerate(fps):
            if j == i: continue
            g = min(g, min(dedge(q, fq) for q in fps[i]), min(dedge(q, fps[i]) for q in fq))
        return g
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        if i in big:
            tw, td = w * 0.75, d * 0.75; h = R.uniform(110, 140); gm = glass if len(big) == 2 and i == order[0] else glass2
            pw, pd = w * 0.95, d * 0.9
            b.box(x, y, 0, pw, pd, 9, a, podium, top=False)                                 # glazed podium
            solid(b, x, y, 9, pw + 0.6, pd + 0.6, 0.5, a, M["slab"], top=M_roof)            # podium cornice
            b.box(x, y, 9.5, tw, td, h - 9.5, a, gm, top=M_roof)
            for su in (-1, 1):   # chunky corner pilasters and slim vertical fins on the curtain wall
                for sv in (-1, 1):
                    solid(b, *rot(x, y, a, su * tw / 2, sv * td / 2), 9.5, 1.0, 1.0, h - 9.5 + 0.3, a, M["crown"], bottom=False)
            for s_ in (-1, 1):
                for u in np.linspace(-tw / 2, tw / 2, 5)[1:-1]:
                    solid(b, *rot(x, y, a, u, s_ * (td / 2 + 0.3)), 9.5, 0.3, 0.6, h - 9.5, a, M["crown"], bottom=False,
                          sides=(0, 1, 3) if s_ < 0 else (1, 2, 3))
                for v in np.linspace(-td / 2, td / 2, 5)[1:-1]:
                    solid(b, *rot(x, y, a, s_ * (tw / 2 + 0.3), v), 9.5, 0.6, 0.3, h - 9.5, a, M["crown"], bottom=False,
                          sides=(0, 1, 2) if s_ > 0 else (0, 2, 3))
            solid(b, x, y, h, tw - 1.2, td - 1.2, 0.5, a, cold, bottom=False)               # cold crown line
            solid(b, x, y, h + 0.5, tw - 1.4, td - 1.4, 6, a, M["crown"], top=M_roof, bottom=False)
            for s_ in (0, 1):   # vertical fins on the crown screen, front and back
                for u in np.arange(-(tw - 1.4) / 2 + 0.75, (tw - 1.4) / 2 - 0.5, 1.5):
                    fx, fy = rot(x, y, a, u, (s_ * 2 - 1) * ((td - 1.4) / 2 + 0.2))
                    solid(b, fx, fy, h + 0.5, 0.12, 0.4, 6.0, a, M["crown"], bottom=False)
            if i == order[0]:   # helipad with a lit ring and an H
                pr = min(tw, td) * 0.42
                b.cyl(x, y, h + 6.5, pr, 0.4, M["pad"], segs=16)
                b.cyl(x, y, h + 6.9, pr * 0.9, 0.05, cold, segs=16, cap=False)
                up = np.array((0, 0, 1.0))
                for (u0, v0, u1, v1) in ((-1.6, -2.2, -1.1, 2.2), (1.1, -2.2, 1.6, 2.2), (-1.1, -0.25, 1.1, 0.25)):
                    qf(b, [(*rot(x, y, a, u0, v0), h + 6.92), (*rot(x, y, a, u1, v0), h + 6.92),
                           (*rot(x, y, a, u1, v1), h + 6.92), (*rot(x, y, a, u0, v1), h + 6.92)], cold, up)
            else:               # thin mast and plant on the crown roof
                b.cyl(x, y, h + 6.5, 0.35, 14, bronze, segs=6, r_top=0.05)
                for k in range(4):
                    ac_unit(b, *rot(x, y, a, (k - 1.5) * 1.8, -(td - 1.4) / 4), h + 6.5, a, M)
            # lobby canopy on two bronze columns, closed underside, cold light along its edge
            cw = w * 0.4; cx, cy = rot(x, y, a, 0, -pd / 2 - 2.5)
            solid(b, cx, cy, 4.6, cw, 5, 0.45, a, bronze, top=M["slab"], sides=(0, 1, 3))
            side_face(b, cx, cy, a, -cw / 2, cw / 2, -2.52, 4.65, 4.95, cold, -1)
            for s_ in (-1, 1):
                b.cyl(*rot(cx, cy, a, s_ * (cw / 2 - 0.5), -2.0), 0, 0.22, 4.6, bronze, segs=8, cap=False)
            if rank <= 1:   # the only screens in the district: beside the canopy and high on the tower
                sw = min(w * 0.22, 6.0)
                for s_ in (-1, 1):
                    if R.random() < 0.7:
                        panel(b, *rot(x, y, a, s_ * (cw / 2 + sw / 2 + 0.8), -pd / 2 - 0.3), 5.0, a, sw, sw * 0.5, pick("wide"))
                sw = min(tw * 0.6, 14)
                panel(b, *rot(x, y, a, R.uniform(-(tw - sw) / 2, (tw - sw) / 2), -td / 2 - 0.78), R.uniform(14, 24), a, sw, sw * 0.5, pick("wide"))   # in front of the fins
            continue
        # --- villa compound: wall + closed gate, house, garage, pool, hedge, maybe a booth --
        m = villas(); h1 = R.uniform(3.6, 4.4)
        mg = max(0.15, min(2.0, gap(i) / 2 - 0.45))   # compound wall margin: neighbours' walls never meet
        sgn = R.choice([-1, 1])
        hw = min(w * 0.62, w - 8.2); hd = d * 0.45
        hu = -sgn * (w / 2 - 0.8 - hw / 2); hv = R.uniform(-1, 0.5)
        hx, hy = rot(x, y, a, hu, hv)
        b.box(hx, hy, 0, hw, hd, h1, a, m, top=False)
        z1 = h1 + 0.3
        solid(b, hx, hy, h1, hw + 0.6, hd + 0.6, 0.3, a, M["slab"], top=M_roof)             # roof slab with overhang
        side_face(b, hx, hy, a, -hw * 0.4, hw * 0.4, -hd / 2 - 0.35, h1 + 0.08, h1 + 0.22, cold, -1)
        # upper volume, turned a little, kept inside the slab; a glass rail round the terrace
        ua = R.choice([0.0, 0.0, R.uniform(-0.25, 0.25)])
        uw, ud = hw * R.uniform(0.55, 0.8), hd * R.uniform(0.6, 0.85)
        ex = abs(math.cos(ua)) * uw / 2 + abs(math.sin(ua)) * ud / 2; ey = abs(math.sin(ua)) * uw / 2 + abs(math.cos(ua)) * ud / 2
        mu, mv = max(0.0, hw / 2 - 0.6 - ex), max(0.0, hd / 2 - 0.6 - ey)
        ux, uy = rot(hx, hy, a, R.uniform(-mu, mu), R.uniform(-mv, mv))
        b.box(ux, uy, z1, uw, ud, 3.4, a + ua, villas(), top=False)
        solid(b, ux, uy, z1 + 3.4, uw + 1.2, ud + 1.0, 0.35, a + ua, bronze if R.random() < 0.5 else M["slab"], top=M_roof)
        if R.random() < 0.5:
            ac_unit(b, ux, uy, z1 + 3.75, a + ua, M)
        rw_, rd_ = hw + 0.6, hd + 0.6
        for (du, dv, ww_, dd_) in ((0, -rd_ / 2 + 0.05, rw_, 0.04), (0, rd_ / 2 - 0.05, rw_, 0.04),
                                   (-rw_ / 2 + 0.05, 0, 0.04, rd_ - 0.18), (rw_ / 2 - 0.05, 0, 0.04, rd_ - 0.18)):
            solid(b, *rot(hx, hy, a, du, dv), z1, ww_, dd_, 1.0, a, M["rail"], bottom=False)
        # garage at the front corner, on the gate side: plain stone box, recessed-looking door with a frame
        gu = sgn * (w / 2 - 3.4); gv = -d / 2 + 3.6
        gx, gy = rot(x, y, a, gu, gv)
        solid(b, gx, gy, 0, 6, 6, 3.0, a, M["annex"], top=False, bottom=False)
        solid(b, gx, gy, 3.0, 6.4, 6.4, 0.3, a, M["slab"], top=M_roof)
        side_face(b, gx, gy, a, -2.4, 2.4, -3.04, 0, 2.5, M["gdoor"], -1)
        for (u0, u1, z0_, z1_) in ((-2.7, -2.4, 0, 2.8), (2.4, 2.7, 0, 2.8), (-2.4, 2.4, 2.5, 2.8)):
            solid(b, *rot(gx, gy, a, (u0 + u1) / 2, -3.1), z0_, u1 - u0, 0.2, z1_ - z0_, a, M["coping"], bottom=False, sides=(0, 1, 3))
        dx_, dy_ = rot(x, y, a, gu, -d / 2 - 1.5)      # drive from the gate to the garage
        p.face([(*rot(dx_, dy_, a, u, v), 0.35) for u, v in ((-2.5, -1.5), (2.5, -1.5), (2.5, 2.2), (-2.5, 2.2))],
               [(0, 0), (1, 0), (1, 1), (0, 1)], drive)
        if R.random() < 0.45:
            car(p, *rot(x, y, a, gu - sgn * 7.2, -d / 2 + 2.4), a + 0.02, M)
        # pool behind the house with a stone edge
        pv0 = hv + hd / 2 + 1.0; pv1 = min(pv0 + 3.6, d / 2 - 0.6)
        if pv1 - pv0 > 1.5:
            pu = -sgn * R.uniform(1, 3); pl = w * 0.44
            px_, py_ = rot(x, y, a, pu, (pv0 + pv1) / 2)
            p.face([(*rot(px_, py_, a, u, v), 0.25) for u, v in ((-pl / 2, -(pv1 - pv0) / 2), (pl / 2, -(pv1 - pv0) / 2),
                                                                   (pl / 2, (pv1 - pv0) / 2), (-pl / 2, (pv1 - pv0) / 2))],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], pool_m)
            pd_ = pv1 - pv0
            for (du, dv, ww_, dd_) in ((0, -pd_ / 2 - 0.25, pl + 1.0, 0.5), (0, pd_ / 2 + 0.25, pl + 1.0, 0.5),
                                       (-pl / 2 - 0.25, 0, 0.5, pd_), (pl / 2 + 0.25, 0, 0.5, pd_)):
                solid(p, *rot(px_, py_, a, du, dv), 0.15, ww_, dd_, 0.3, a, M["pool_edge"], bottom=False)
        # front garden: a tree in the far corner, sometimes an odd bronze sculpture; cold garden lights
        if mg >= 1.6:
            tree_round(p, *rot(x, y, a, -sgn * (w / 2 - 2.2), -d / 2 + 0.6), 0.15, R.uniform(0.8, 1.0))
        if R.random() < 0.4 and mg >= 0.9:
            sx_, sy_ = rot(x, y, a, -sgn * (w / 2 - 6.0), -d / 2 + 0.4)
            solid(p, sx_, sy_, 0.15, 1.2, 1.2, 0.9, a, M["post"], top=M["coping"], bottom=False)
            if R.random() < 0.5:
                p.sphere(sx_, sy_, 2.25, 1.2, bronze, segs=10, rings=5)
            else:
                p.tube((sx_, sy_, 1.05), (*rot(sx_, sy_, a, 0.9, 0.3), 3.6), 0.35, bronze, segs=6)
                p.tube((*rot(sx_, sy_, a, 0.9, 0.3), 3.6), (*rot(sx_, sy_, a, -0.6, -0.2), 4.4), 0.3, bronze, segs=6)
        for t_ in (-1.3, 1.3):   # lights along the drive
            for vv in ((-d / 2 - 0.5, -d / 2 + 0.3) if mg >= 1.0 else (-d / 2 + 0.3,)):
                lx_, ly_ = rot(x, y, a, gu + t_ * 2.1, vv)
                p.cyl(lx_, ly_, 0.15, 0.09, 0.6, M["lamp"], segs=6, cap=False)
                p.cyl(lx_, ly_, 0.75, 0.13, 0.12, cold, segs=6)
        for k in range(int(R.integers(2, 5)) if mg >= 1.3 else 0):   # slender dark cypresses along the side walls
            cu = R.choice([-1, 1]) * (w / 2 + mg / 2 - 0.1); cv = R.uniform(-d / 2 + 8, d / 2 - 1.0)
            tx, ty = rot(x, y, a, cu, cv); hc = R.uniform(5, 8)
            p.cyl(tx, ty, 0.15, min(0.7, mg / 2 - 0.3), hc, hedge, segs=6, r_top=0.0, cap=False, phase=R.uniform(0, 6.28))
        if mg >= 1.2:   # hedge along the back wall
            hx2, hy2 = rot(x, y, a, 0, d / 2 + 0.15 + (mg - 0.5) / 2)
            p.box(hx2, hy2, 0, w + 1, mg - 0.5, 3.6, a, hedge, us=4, vs=4)
        # walls 3.2 m high with coping, corner posts, closed steel gate between lit pillars
        U, V, H_ = w / 2 + mg, d / 2 + mg, 3.2
        for su in (-1, 1):
            for sv in (-1, 1):
                solid(p, *rot(x, y, a, su * U, sv * V), 0, 0.8, 0.8, 3.6, a, M["post"], top=M["coping"], bottom=False)
        wall_run(p, x, y, a, -U + 0.4, U - 0.4, V, H_, 0.5, M)
        for su in (-1, 1):
            wall_run(p, *rot(x, y, a, su * U, 0), a + math.pi / 2, -V + 0.4, V - 0.4, 0, H_, 0.5, M)
        gq = sgn * min(w / 2 - 3.4, w / 2 + mg - 4.0)   # outer gate pillar stays clear of the corner post
        wall_run(p, x, y, a, -U + 0.4, gq - 3.6, -V, H_, 0.5, M)
        wall_run(p, x, y, a, gq + 3.6, U - 0.4, -V, H_, 0.5, M)
        gx2, gy2 = rot(x, y, a, gq, -V)
        solid(p, gx2, gy2, 0.08, 5.6, 0.12, 2.6, a, M["gate"], bottom=False)
        for zr in (0.5, 2.2):
            solid(p, gx2, gy2, zr, 5.6, 0.24, 0.12, a, M["gate"], sides=(0, 2))
        for s in (-1, 1):   # gate pillars with cold lamps
            ex_, ey_ = rot(x, y, a, gq + s * 3.2, -V)
            solid(p, ex_, ey_, 0, 0.8, 0.8, 3.6, a, M["post"], top=cold, bottom=False)
        if rank <= 1 and mg >= 1.9 and R.random() < 0.5:   # guard booth by the gate on main streets, window towards the gate
            bx, by = rot(x, y, a, gq - sgn * 5.5, -d / 2 - 0.55)
            solid(b, bx, by, 0, 2.4, 2.2, 2.6, a, M["annex"], top=False, bottom=False)
            solid(b, bx, by, 2.6, 3.0, 2.8, 0.25, a, M["slab"], top=M_roof)
            Qb = lambda u, v, z: (*rot(bx, by, a, u, v), z)
            qf(b, [Qb(sgn * 1.22, -0.8, 1.1), Qb(sgn * 1.22, 0.8, 1.1), Qb(sgn * 1.22, 0.8, 2.1), Qb(sgn * 1.22, -0.8, 2.1)], cold,
               np.array((*rot(0, 0, a, sgn, 0), 0.0)))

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
                la = math.atan2(uy, ux)
                p.cyl(lx, ly, 0, 0.11, 6.6, M["lamp"], segs=6, cap=False)
                hx_, hy_ = rot(lx, ly, la, 0, -0.6)       # arm out over the street
                solid(p, hx_, hy_, 6.5, 0.24, 1.6, 0.14, la, M["lamp"])
                solid(p, *rot(lx, ly, la, 0, -1.1), 6.42, 0.2, 0.6, 0.08, la, cold, top=False)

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
        runs = [(1.0, tg - 10), (tg + 10, L_ - 1.0)] if on_gate else [(1.0, L_ - 1.0)]
        for t0, t1 in runs:
            if t1 - t0 < 1: continue
            tm = (t0 + t1) / 2; wx, wy = a0[0] + ux * tm, a0[1] + uy * tm
            solid(p, wx, wy, 0, t1 - t0, 0.8, 5.5, ang, M["wall"], top=False, bottom=False, sides=(0, 2))
            solid(p, wx, wy, 5.5, t1 - t0, 1.2, 0.22, ang, M["coping"], sides=(0, 2))
            if on_gate:   # posts at the gate opening
                for te in [t_ for t_ in (t0, t1) if abs(t_ - tg) < 11]:
                    solid(p, a0[0] + ux * te, a0[1] + uy * te, 0, 1.6, 1.6, 6.8, ang, M["post"], top=cold, bottom=False)
        for t in np.arange(20, L_ - 10, 40):   # pilasters with cold caps
            if on_gate and abs(t - tg) < 14: continue
            solid(p, a0[0] + ux * t, a0[1] + uy * t, 0, 1.4, 1.4, 6.2, ang, M["post"], top=cold, bottom=False)
    for i, q in enumerate(Pin):   # corner posts over the wall joints, watchtowers just inside
        a_ = math.atan2(Pin[(i + 1) % len(Pin)][1] - q[1], Pin[(i + 1) % len(Pin)][0] - q[0])
        solid(p, *q, 0, 2.2, 2.2, 6.6, a_, M["post"], top=M["coping"], bottom=False)
        dx, dy = cx0 - q[0], cy0 - q[1]; L_ = math.hypot(dx, dy); tx, ty = q[0] + dx / L_ * 7, q[1] + dy / L_ * 7
        solid(p, tx, ty, 0, 3, 3, 11, 0, M["post"], top=False, bottom=False)
        solid(p, tx, ty, 11, 4.4, 4.4, 2.6, 0, M["cabin"], top=False)
        for k in range(4):   # cold slit windows all round the cabin
            qa = k * math.pi / 2
            side_face(p, tx, ty, qa, -1.6, 1.6, -2.23, 12.0, 12.6, cold, -1)
        solid(p, tx, ty, 13.6, 5.0, 5.0, 0.3, 0, M["slab"], top=M_roof)
        p.box(tx, ty, 13.9, 0.6, 0.6, 0.5, 0, cold)
    gx, gy = gate[0] + 0.5, gate[1]
    for s in (-1, 1):   # gatehouses (kit walls, real windows, door towards the road), barrier, bollards
        hx, hy = gx + 4, gy + s * 13
        b.box(hx, hy, 0, 5, 6, 3.6, -math.pi / 2, gh_spec, top=False)
        solid(b, hx, hy, 3.6, 6.8, 5.8, 0.35, 0, M["slab"], top=M_roof)
        solid(p, gx + 1, gy + s * 9.5, 0, 1.6, 1.6, 7.5, 0, M["post"], top=cold, bottom=False)
    for k in range(10):   # red / white barrier arm
        solid(p, gx + 2, gy - 7.0 + k * 1.5 + 0.75, 1.0, 0.25, 1.5, 0.25, 0, bar_r if k % 2 == 0 else bar_w, sides=(0, 1, 2, 3) if k in (0, 9) else (1, 3))
    for k in range(-3, 4):
        p.cyl(gx + 7, gy + k * 2.2, 0, 0.25, 0.9, M["bollard"], segs=8)
    b.finish(c); p.finish(c)
