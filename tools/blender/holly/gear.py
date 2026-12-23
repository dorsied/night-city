"""Hat, hair, boots, gun belt, holster and revolver."""
import bpy, math, numpy as np
from mathutils import Vector as V, Matrix, noise
from mathutils.bvhtree import BVHTree
from geo import Geo, spline, oval, TAU
X, Y, Z = np.eye(3)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- hat
def hat(hc):
    """hc: centre of the head at the hat line. Pinched crown, brim rolled up at the sides."""
    n = 72; t = np.arange(n) / n * TAU; cs, sn = np.cos(t), np.sin(t)         # t=0 her left, t=pi/2 back
    rx, ry = .083, .104; R = []
    def ringat(f, z, dz=0): return np.c_[cs * rx * f, sn * ry * f, z + dz * np.ones(n)]
    # crown profile from the sweatband up
    for f, z in ((1.0, .0), (1.0, .012), (.985, .035), (.955, .065), (.915, .092), (.86, .110), (.76, .120), (.60, .122), (.40, .121), (.18, .120)):
        r = ringat(f, z); k = smooth(.03, .115, z)
        front = np.clip(-sn, 0, 1)
        r[:, 2] += k * (.018 * front ** 2 + .006 * np.clip(sn, 0, 1) ** 2 - .004)                    # taller at the front
        pinch = np.exp(-((np.abs(cs) - .55) / .30) ** 2) * front                                      # side pinches
        r[:, 0] *= 1 - .24 * k * pinch; r[:, 1] *= 1 - .05 * k * pinch
        crease = np.exp(-(r[:, 0] / .020) ** 2) * (1 - .5 * np.exp(-((r[:, 1] + .09) / .03) ** 2) * (f > .8))
        r[:, 2] -= .034 * smooth(.09, .118, z) * crease * (f < .95)                                   # centre dent
        R.append(r)
    crown = Geo().loft(R, cap=(False, True)).make("HatCrown", 1)
    B = []
    def brim(d, side):
        w = .104 + .004 * np.abs(sn) ** 2; q = d / 1.0
        x = cs * (rx + w * q * (1 - .20 * q ** 2 * np.abs(cs) ** 3)); y = sn * (ry + w * q)
        roll = np.abs(cs) ** 2.2
        z = .050 * roll * q ** 2.0 - .010 * (np.clip(-sn, 0, 1) ** 2) * q ** 1.3 - .024 * np.clip(sn, 0, 1) ** 2 * q ** 1.4 - .006 * q
        z += .010 * np.sin(t * 2 + .8) * q ** 2 + .006 * np.sin(3 * t + 1) * q ** 2                     # worn, uneven edge
        return np.c_[x, y, z + side]
    for d in (0, .12, .3, .5, .7, .86, .97): B.append(brim(d, .0022))
    B.append(brim(1.0, 0))
    for d in (.97, .86, .7, .5, .3, .12, 0): B.append(brim(d, -.0022))
    br = Geo().loft(B, cap=(False, False)).make("HatBrim", 1)
    band = Geo().loft([ringat(f, z) + np.c_[0 * t, 0 * t, .0025 * np.sin(t * 2)] for f, z in ((1.0, .001), (1.028, .002), (1.034, .012), (1.022, .024), (.985, .026))], cap=(False, False))
    band.tube([(rx * 1.03, .010, .001), (rx * 1.075, .014, .012), (rx * 1.02, .018, .025)], .0065, 8, .5)
    band.tube([(rx * 1.05, .016, .012), (rx * 1.10, .034, .004), (rx * 1.12, .050, -.003)], [.006, .008, .004], 8, .35)
    bd = band.make("HatBand", 1)
    M = Matrix.Translation(V(hc)) @ Matrix.Rotation(math.radians(-5), 4, 'Y') @ Matrix.Rotation(math.radians(-9), 4, 'X') @ Matrix.Scale(.98, 4)
    for o in (crown, br, bd): o.data.transform(M)
    return [crown, br, bd]


# ---------------------------------------------------------------- hair
def hair(body, hc, seed=4):
    """Short messy bob made of overlapping brush-stroke shaped locks: parted bangs, a lock falling
    between the eyes, side pieces in front of the ears, flicked-out ends at the nape."""
    r = np.random.default_rng(seed); bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get()); hc = np.array(hc, float)
    c = hc + (0, .006, -.022); g = Geo()
    def surf(az, el, out):
        """Point above the skull. az 0 = front, + = her left. el from the crown (90) down."""
        d = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        h = bvh.ray_cast(V(c + d * .5), V(-d)); p = np.array(h[0]) if h[0] else c + d * .09
        if el < .15: rad = min(np.linalg.norm(p - c), .112); p = c + d * rad                          # ignore ears and jaw
        return p + d * out, d
    def lock(az0, az1, el0, el1, w, lift, flick, curl=0.0, thick=.42, tip=.10, n=11, hang=0.0):
        P = []; D = []
        for i in range(5):
            t = i / 4; az = az0 + (az1 - az0) * t ** 1.2; el = el0 + (el1 - el0) * t
            p, d = surf(az, max(el, -.62), .008 + lift * math.sin(math.pi * min(t * 1.05, 1)) ** .8)
            if el < -.62: p = p + np.array([0, 0, -.1 * (-.62 - el)])
            q = p - hc; over = smooth(-.028, .004, q[2] + q[1] * .16)                                # tucked under the hat
            k = np.hypot(q[0] / .083, q[1] / .104); p = hc + q * np.array([1, 1, 0]) * (1 - over * (1 - min(1, .86 / k))) + Z * q[2]
            P.append(p); D.append(d)
        d = D[-1] * (1, 1, 0); side = np.cross(Z, d)
        e = P[-1] + d * flick + side * curl + np.array([0, 0, -abs(P[-1][2] - P[-2][2]) * (.75 + hang)]); P.append(e)
        P = spline(P, n); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
        for i, p in enumerate(P):
            t = i / (n - 1); o = p - c; o = o - T[i] * (o @ T[i]); o /= np.linalg.norm(o); s = np.cross(T[i], o)
            k = w * (.55 + .45 * smooth(0, .3, t)) * (1 - .95 * smooth(.58, 1.0, t) ** 1.7)
            prof = [(-1, -.15), (-.62, .55), (-.12, 1.0), (.30, .72), (.72, .60), (1, -.15), (.4, -.55), (-.4, -.55)]
            R.append([p + s * k * a + o * k * thick * b for a, b in prof])
        g.loft(R, cap=(True, True))
    rad = math.radians
    # under layer, then volume, then loose strands on top
    for layer, (cnt, lift, w, eln, spread) in enumerate(((30, .002, .021, -52, 5), (30, .010, .019, -40, 7), (24, .016, .014, -30, 10))):
        for i in range(cnt):
            a = -180 + 360 * (i + .5 * (layer % 2)) / cnt + r.uniform(-4, 4)
            if abs(a) < 52: continue
            back = smooth(95, 170, abs(a)); sgn = 1 if a > 0 else -1
            el = eln - 8 * back + r.uniform(-7, 7) + (6 if abs(a) < 75 else 0)
            lock(rad(a), rad(a + r.uniform(-1, 1) * spread - sgn * 6 * (1 - back)), rad(48), rad(el), w * r.uniform(.85, 1.2), lift,
                 r.uniform(.002, .014) * (1 + layer * .4) + .006 * back, r.uniform(-.012, .012) - sgn * .008 * (1 - back), hang=r.uniform(-.2, .4))
    # side pieces framing the face
    for s in (-1, 1):
        for a, el, w, fl in ((60, -44, .016, .000), (66, -52, .018, .004), (74, -46, .017, .010), (55, -28, .012, .002)):
            lock(rad(s * (a - 6)), rad(s * a), rad(45), rad(el + r.uniform(-4, 4)), w, .010, fl, -s * .010 * (a < 64))
    # bangs: parted above her right eye, swept to both sides
    for a0, a1, el, w, li, fl, cu in ((-44, -58, -8, .015, .010, .006, -.006), (-34, -50, -4, .015, .012, .006, -.008), (-24, -36, 5, .014, .013, .008, -.006),
                                      (-16, -20, 7, .012, .014, .008, .000), (-12, -4, -13, .0110, .013, .008, .004), (-7, 5, -1, .012, .014, .008, .006),
                                      (0, 17, 5, .015, .014, .008, .008), (8, 29, -2, .016, .013, .008, .008), (18, 41, -6, .016, .012, .006, .010),
                                      (30, 53, -8, .016, .011, .006, .008), (42, 60, -18, .014, .010, .004, .006), (-40, -62, -20, .013, .009, .004, -.004)):
        lock(rad(a0), rad(a1), rad(52), rad(el), w, li, fl, cu, thick=.34, hang=.1)
    return g.make("Hair", 0)


# ---------------------------------------------------------------- boots
def boots(rig):
    out = []
    for s, sx in (("L", 1), ("R", -1)):
        b = rig.data.bones[f"foot.{s}"]; a = np.array(b.head_local); d = np.array(b.tail_local) - a; d[2] = 0; d /= np.linalg.norm(d); sd = np.cross(d, Z)
        at = lambda f, z, o=0: np.array([a[0], a[1], 0]) + d * f + Z * z + sd * o
        # y along the foot: -0.055 heel back, +0.205 toe tip
        secs = [(-.060, .020, .050, .085), (-.054, .029, .047, .108), (-.030, .035, .043, .128), (.000, .036, .038, .135), (.030, .035, .030, .120),
                (.060, .036, .021, .096), (.090, .040, .015, .078), (.120, .041, .013, .066), (.150, .035, .014, .056), (.178, .024, .016, .046), (.198, .012, .019, .036)]
        g = Geo(); g.loft([oval(at(f, (lo + hi) / 2), sd, Z, w, (hi - lo) / 2, 20, 2.5) for f, w, lo, hi in secs])
        g.loft([oval(at(-.012 - .006 * k, z), sd, d, rw, rl, 20) for k, (z, rw, rl) in enumerate(((.085, .036, .046), (.11, .036, .044), (.13, .035, .040), (.15, .034, .038)))], cap=(False, True))
        up = g.make(f"Boot.{s}", 1)
        so = Geo(); out_ = []
        for h in (1, 0):
            pts = [(-.064, .0), (-.058, .026), (-.02, .036), (.03, .034), (.065, .036), (.10, .044), (.13, .043), (.16, .034), (.185, .022), (.207, .0)]
            def zl(f): return np.interp(f, [-.06, 0, .04, .09, .15, .21], [.043, .037, .026, .009, .008, .013]) + (0.006 if h else 0)
            ring = [at(f, zl(f), w) for f, w in pts] + [at(f, zl(f), -w) for f, w in pts[-2:0:-1]]
            out_.append(np.array(ring))
        so.loft(out_)
        so.loft([oval(at(-.026 + .004 * k, z), sd, d, w, l, 16, 3) for k, (z, w, l) in enumerate(((.042, .033, .036), (.020, .029, .031), (0, .027, .028)))])
        sl = so.make(f"Sole.{s}", 0, 40); out += [up, sl]
    return out


# ---------------------------------------------------------------- gun belt
def gunbelt(pants, rig):
    bvh = BVHTree.FromObject(pants, bpy.context.evaluated_depsgraph_get()); n = 96; P = []
    zb = lambda x: 1.082 + .20 * x
    for i in range(n):
        t = TAU * i / n; d = np.array([math.cos(t), math.sin(t), 0]); x = .12 * d[0]; o = np.array([0, -.005, zb(x)])
        h = bvh.ray_cast(V(o + d * .5), V(-d)); p = np.array(h[0]); p[2] = zb(p[0]); P.append(p + d * .003)
    P = np.array(P)
    for _ in range(5): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    d = np.c_[np.cos(np.arange(n) / n * TAU), np.sin(np.arange(n) / n * TAU), np.zeros(n)]
    g = Geo(); h = .021
    g.loft([P - Z * h, P - Z * h + d * .005, P - Z * (h * .5) + d * .007, P + Z * (h * .5) + d * .007, P + Z * h + d * .005, P + Z * h], cap=(False, False))
    belt = g.make("Belt")
    br = Geo(); lo = Geo()
    for a in list(range(20, 172, 8)) + list(range(200, 245, 8)):                 # cartridges round the back and side
        i = int(a / 360 * n); p = P[i] + d[i] * .013; f = np.array([-d[i][1], d[i][0], 0])
        br.loft([oval(p + Z * z, f, d[i], w, w, 10) for z, w in ((-.020, .0052), (-.016, .0045), (.008, .0045), (.014, .0040), (.021, .0022), (.024, .0006))])
        lo.loft([oval(p + Z * z - d[i] * .001, f, d[i], .0068, .0062, 10) for z in (-.007, .007)], cap=(False, False))
    k = int(.75 * n); p = P[k] + d[k] * .009; f = X; fr = d[k]                      # buckle
    st = Geo()
    ring = lambda w, hh, o: oval(p + fr * o, f, Z, w, hh, 28, 4.5)
    st.loft([ring(.031, .025, 0), ring(.033, .027, .003), ring(.031, .025, .006), ring(.024, .018, .006), ring(.022, .016, .003)], cap=(False, False))
    st.tube([p + fr * .005 - X * .024, p + fr * .009, p + fr * .005 + X * .026], .0024, 8)
    for a in (232, 306, 330, 350):
        i = int(a / 360 * n); q = P[i] + d[i] * .007; f2 = np.array([-d[i][1], d[i][0], 0])
        st.loft([oval(q + d[i] * o, f2, Z, w, w, 14) for o, w in ((0, .0125), (.003, .0125), (.006, .007), (.007, .001))])
    # holster on her right hip
    i = int(181 / 360 * n); top = P[i] + d[i] * .022 - Z * .022; dn = np.array([-.10, -.06, -1.0]); dn /= np.linalg.norm(dn)
    ax = np.cross(dn, X * -1); ax /= np.linalg.norm(ax); ay = np.cross(dn, ax)          # ax fore-aft
    H = Geo()
    prof = [(-.012, .036, .017), (.0, .037, .018), (.045, .034, .017), (.09, .028, .0155), (.14, .0235, .0145), (.180, .022, .0135), (.186, .017, .010)]
    H.loft([oval(top + dn * l, ax, ay, a_, b_, 20, 2.6) for l, a_, b_ in prof], cap=(False, True))
    H.loft([oval(top + dn * l, ax, ay, a_, b_, 20, 2.6) for l, a_, b_ in ((.050, .0355, .0185), (.054, .0375, .0205), (.066, .0365, .0205), (.070, .034, .0175))], cap=(False, False))
    H.loft([oval(top + dn * l, ax, ay, a_, b_, 20, 2.6) for l, a_, b_ in ((.118, .0275, .0165), (.122, .0290, .0185), (.133, .0280, .0185), (.137, .0255, .0160))], cap=(False, False))
    H.box(top + dn * .06 - ay * .012 * np.sign(ay @ d[i]), (ax, ay, dn), (.043, .0035, .098), .2)        # backing skirt
    H.box(top - dn * .010 - ay * .012 * np.sign(ay @ d[i]), (ax, ay, dn), (.026, .004, .034), .2)
    th = rig.data.bones["thigh.R"]; q = np.array(th.head_local.lerp(th.tail_local, .28)); ring = []
    zt = (top + dn * .128)[2]
    for j in range(48):
        t = TAU * j / 48; e = np.array([math.cos(t), math.sin(t), 0]); o = np.array([q[0], q[1], zt + .10 * (math.cos(t) * -.12)])
        h = bvh.ray_cast(V(o), V(e)); ring.append((np.array(h[0]) if h[0] else o + e * .075) + e * .003)
    ring = np.array(ring)
    for _ in range(4): ring = (np.roll(ring, 1, 0) + 2 * ring + np.roll(ring, -1, 0)) / 4
    e = np.c_[np.cos(np.arange(48) / 48 * TAU), np.sin(np.arange(48) / 48 * TAU), np.zeros(48)]
    strap = Geo().loft([ring - Z * .010, ring - Z * .008 + e * .004, ring + Z * .008 + e * .004, ring + Z * .010], cap=(False, False)).make("ThighStrap")
    hol = H.make("Holster", 1)
    # revolver, seated in the holster: b = barrel direction, f = towards the front
    b, f, w = dn, ax if ax[1] < 0 else -ax, ay; o = top + dn * .012
    s2 = Geo(); wd = Geo()
    s2.loft([oval(o - b * l, f, w, .0195, .0195, 24, fn=lambda t: 1 - .10 * max(0, math.cos(6 * t)) ** 6) for l in (-.006, .0, .030)] + [oval(o - b * .034, f, w, .016, .016, 24)])
    s2.box(o - b * .040 + f * .001, (f, w, b), (.021, .0085, .010), .3); s2.box(o - b * .020 + f * .0215, (f, w, b), (.003, .006, .030), .3)
    s2.tube([o - b * .044 + f * .012, o - b * .056 + f * .016, o - b * .064 + f * .008], [.0042, .0036, .0025], 8, .8)      # hammer
    s2.tube([o - b * .030 - f * .019, o - b * .024 - f * .034, o - b * .036 - f * .044, o - b * .050 - f * .036, o - b * .050 - f * .020], .0021, 8)    # trigger guard
    s2.tube([o - b * .040 - f * .020, o - b * .036 - f * .029, o - b * .031 - f * .034], .0019, 6)
    gp = spline([o - b * .046 - f * .004, o - b * .066 - f * .012, o - b * .090 - f * .030, o - b * .108 - f * .052], 8); gw = [.0125, .0125, .0125, .0130, .0140, .0150, .0158, .0150]
    wd.tube(gp, gw, 14, .72)
    return [belt, hol, strap, br.make("Cartridges", 0, 50), lo.make("Loops"), st.make("Buckles", 0, 45), s2.make("Revolver", 0, 35), wd.make("Grip", 1)]
