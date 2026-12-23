"""Clothes: pants and shirt are grown from the body surface, the poncho is a real cloth
simulation draped over them, and the fur lapel follows the draped cloth."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector as V, noise
from mathutils.bvhtree import BVHTree
from body import co, set_co
import skin
TAU = 2 * math.pi


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mesh(name, verts, faces, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    if uv is not None:
        l = me.uv_layers.new(name="UVMap"); uv = np.asarray(uv, float)
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); l.data.foreach_set("uv", uv[li].ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def grid(nr, nc, closed=True, flip=False):
    F = []
    for r in range(nr - 1):
        for c in range(nc if closed else nc - 1):
            q = (r * nc + c, r * nc + (c + 1) % nc, (r + 1) * nc + (c + 1) % nc, (r + 1) * nc + c); F.append(q[::-1] if flip else q)
    return F


def fbm(p, s, o=3):
    return noise.fractal(V(p) * s, 1.0, 2.0, o)


def part_of(body, name, keep):
    """Copies the body faces whose vertices all satisfy keep."""
    v = co(body.data); f = [tuple(p.vertices) for p in body.data.polygons]
    k = keep; f = [q for q in f if all(k[i] for i in q)]
    used = sorted({i for q in f for i in q}); m = {o: n for n, o in enumerate(used)}
    ob = mesh(name, v[used], [tuple(m[i] for i in q) for q in f]); return ob, np.array(used)


def outward(ob):
    """Flips the mesh if its normals face the body."""
    p = co(ob.data); d = p * (1, 1, 0)
    if np.einsum('ij,ij->i', normals(ob.data), d).mean() < 0: ob.data.flip_normals()
    return ob


def normals(me):
    n = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", n); return n.reshape(-1, 3)


def relax(ob, it=10, k=.5, hold=None):
    """Laplacian smoothing."""
    import scipy.sparse as sp
    e = skin.edges_of(ob.data); v = co(ob.data); n = len(v)
    A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    d = np.asarray(A.sum(1)).ravel()[:, None]; w = k if hold is None else (k * (1 - hold))[:, None]
    for _ in range(it): v = v + (A @ v / d - v) * w
    set_co(ob.data, v)


# ---------------------------------------------------------------- pants
def pants(body, names, W, rig):
    v = co(body.data); arm = sum(W[:, names.index(n)] for n in names if n.split(".")[0] in ("upper_arm", "forearm", "hand", "fingers", "fingertips", "thumb", "thumbtip"))
    ob, src = part_of(body, "Pants", (v[:, 2] < 1.135) & (v[:, 2] > .125) & (arm < .3))
    p = co(ob.data); relax(ob, 25, .5, hold=smooth(.98, .94, p[:, 2]) * 0 + .2)
    ob.data.update(); p = co(ob.data) + normals(ob.data) * .008
    B = {b.name: b for b in rig.data.bones}
    out = p.copy()
    for i, q in enumerate(p):
        s = "L" if q[0] > 0 else "R"; sx = 1 if q[0] > 0 else -1
        z = q[2]
        kn, an = B[f"shin.{s}"].head_local, B[f"shin.{s}"].tail_local
        th = B[f"thigh.{s}"].head_local
        t = (kn.z - z) / (kn.z - an.z)
        if z < kn.z + .16:
            if t > 0: c = kn.lerp(an, min(t, 1.0))
            else: c = kn.lerp(th, (z - kn.z) / (th.z - kn.z))
            dx, dy = q[0] - c.x, q[1] - c.y; a = math.atan2(dy, dx); r = math.hypot(dx, dy)
            f = smooth(-.12, .62, t)
            tgt = .058 + .042 * smooth(.25, 1.05, t)                              # boot-cut flare
            tgt *= 1 + .12 * smooth(.6, 1, t) * math.sin(a) * -1                  # more over the toe
            r = max(r * (1 - f) + tgt * f, r)
            # folds: soft diagonal bunching at the ankle, a few creases at the knee
            u = noise.noise(V((math.cos(a) * .9 + sx * 5, math.sin(a) * .9, z * 7)))
            r += .012 * smooth(.40, .95, t) * math.sin(z * 95 + a * sx * 1.1 + u * 5)
            r += .0065 * math.exp(-((z - kn.z) / .07) ** 2) * math.sin(z * 120 + 2.4 * math.sin(a + 1.0) + u * 4) * (1 if t > -1 else 0)
            r += .004 * u * f
            out[i, 0] = c.x + math.cos(a) * r; out[i, 1] = c.y + math.sin(a) * r
        # long pull folds radiating from the crotch and seat
        g = math.exp(-((z - 1.0) / .07) ** 2)
        k = .0035 * g * math.sin(q[2] * 120 - abs(q[0]) * 110)
        out[i, 1] += k * (-1 if q[1] < 0 else 1)
    z = out[:, 2]; out[:, 2] = np.where(z < .55, .028 + (z - .125) * (.55 - .028) / (.55 - .125), z)
    set_co(ob.data, out); relax(ob, 2, .4)
    return ob


# ---------------------------------------------------------------- shirt
TH = np.radians([-180, -135, -100, -70, -45, -22, 0, 25, 50, 90, 125, 155, 180])
NECK_Z = np.array([1.500, 1.512, 1.520, 1.512, 1.480, 1.430, 1.375, 1.390, 1.408, 1.420, 1.445, 1.480, 1.500])


def neckline(th, dz=0.0): return np.interp((th + math.pi) % TAU - math.pi, TH, NECK_Z) + dz


def shirt(body, names, W, rig):
    v = co(body.data); g = lambda *a: sum(W[:, names.index(n)] for n in names if n.split(".")[0] in a)
    th = np.arctan2(v[:, 0], -(v[:, 1] + .01))
    keep = (v[:, 2] > 1.05) & (g("head", "thigh", "shin") < .4) & (g("hand", "fingers", "fingertips", "thumb", "thumbtip") < .1) & (v[:, 2] < neckline(th))
    fa = rig.data.bones["forearm.L"]; a, b = np.array(fa.head_local), np.array(fa.tail_local); d = (b - a) / np.linalg.norm(b - a)
    q = v * np.array([1, 1, 1]); q = np.c_[np.abs(v[:, 0]), v[:, 1:]]
    along = (q - a) @ d; armside = g("upper_arm", "forearm") > .5
    keep &= ~(armside & (along > .035))
    ob, src = part_of(body, "Shirt", keep); relax(ob, 20, .5, hold=np.full(len(src), .3))
    p = co(ob.data); n = normals(ob.data); al = along[src]; arm = armside[src]
    o = np.full(len(p), .010)
    for i, x in enumerate(p):
        if arm[i]: o[i] = .013 + .006 * math.sin(al[i] * 130 + 2 * fbm(x, 14)) * float(smooth(-.2, .0, al[i])) + .006 * float(smooth(-.05, .02, al[i]))
        else: o[i] += .005 * fbm((x[0] * 1.4, x[1], x[2] * .5), 16)
    set_co(ob.data, p + n * o[:, None])
    return ob, src


def neck_curve(target, n, dz=0.0, off=0.004, cy=-.01):
    """Closed curve lying on the clothed body at the neckline height."""
    bvh = BVHTree.FromObject(target, bpy.context.evaluated_depsgraph_get()); P = []
    for i in range(n):
        th = -math.pi + TAU * i / n; d = V((math.sin(th), -math.cos(th), 0)); z = float(neckline(th, dz if np.isscalar(dz) else dz[i]))
        h = bvh.ray_cast(V((0, cy, z)) + d * .6, -d)
        hit = h[0]
        # skip the hanging arm when the ray meets it before the shoulder
        P.append((hit if hit else V((0, cy, z)) + d * .06) + d * off)
    P = np.array(P)
    for _ in range(6): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    return P


def collar(under):
    """Shirt collar: stands at the neck on her right, slides off the left shoulder."""
    n = 160; P = neck_curve(under, n, 0, .006); th = -math.pi + TAU * np.arange(n) / n
    left = np.exp(-((th - 1.45) / .95) ** 2)                                      # 1 on the bare-shoulder side
    front = np.exp(-(th / .42) ** 2)
    c = np.array([0, -.01, 0]); out = P - P.mean(0); out[:, 2] = 0; out /= np.linalg.norm(out, axis=1)[:, None]
    up = np.array([0, 0, 1.0]); R = []
    pt = np.exp(-((np.abs(th) - .33) / .15) ** 2)                                 # collar points
    gap = smooth(.05, .22, np.abs(th))
    prof = [(-.004, -.012), (.0, .004), (-.002, .020), (.002, .032), (.009, .035), (.016, .028), (.022, .012), (.027, -.006), (.029, -.016)]
    for k, (o, h) in enumerate(prof):
        t = k / (len(prof) - 1)
        hh = h * (1 - .62 * left) - (t ** 3) * (.030 * pt + .012 * left); oo = o * (1 + .7 * left) + .010 * pt * t
        hh = hh * gap + (1 - gap) * (-.01)
        R.append(P + out * oo[:, None] + up * hh[:, None])
    v = np.concatenate(R); uv = np.c_[np.tile(np.arange(n) / n * 4, len(prof)), np.repeat(np.linspace(0, .3, len(prof)), n)]
    F = [f for f in grid(len(prof), n) if not (abs(th[f[0] % n]) < .055 or abs(th[f[1] % n]) < .055)]
    ob = mesh("ShirtCollar", v, F, uv); m = ob.modifiers.new("s", 'SOLIDIFY'); m.thickness = .003; m.offset = 0; apply(ob)
    return ob


# ---------------------------------------------------------------- poncho
NT, NS = 216, 60


def collider(body):
    """Body copy inflated past the shirt, so the draped poncho clears every layer below it."""
    ob = bpy.data.objects.new("Collider", body.data.copy()); bpy.context.scene.collection.objects.link(ob)
    p = co(ob.data); w = smooth(1.52, 1.44, p[:, 2]); set_co(ob.data, p + normals(ob.data) * (.024 * w)[:, None])
    return ob


def poncho(colliders, under, frames=70, cache=None):
    """cache: .npy with the settled drape; delete it after changing the body or the cloth shape."""
    th = -math.pi + TAU * np.arange(NT) / NT
    drop = -.035 - .035 * np.exp(-(th / .5) ** 2) - .012 * np.exp(-((th - 1.4) / .8) ** 2)
    N = neck_curve(under, NT, drop, .016)
    d = np.c_[np.sin(th), -np.cos(th), 0 * th]
    # rounded square turned to a diamond: points front, back and over each arm
    ph = th + math.radians(9)                                                    # front point swings to her right
    e = 1.02; L = 1 / (np.abs(np.sin(ph) / .60) ** e + np.abs(np.cos(ph) / np.where(np.cos(ph) > 0, .74, .74)) ** e) ** (1 / e)
    base = np.linalg.norm(N[:, :2], axis=1); s = np.linspace(0, 1, NS) ** 1.05
    P, U = [], []
    for k in range(NS):
        r = s[k] * (L - base * .55)
        q = N + d * r[:, None]; q[:, 2] = N[:, 2] + .015 * smooth(0, .1, r) + (1.50 - N[:, 2]) * smooth(0, .12, r) - .02 * s[k]
        P.append(q); U.append(np.c_[d[:, 0] * (base + r), d[:, 1] * (base + r)])
    ob = mesh("Poncho", np.concatenate(P), grid(NS, NT, flip=False), np.concatenate(U) / 1.5 + .5)
    if cache and os.path.exists(cache):
        set_co(ob.data, np.load(cache)); relax(ob, 6, .45); return outward(ob)
    for c in colliders:
        m = c.modifiers.new("Collision", 'COLLISION'); c.collision.thickness_outer = .006; c.collision.cloth_friction = 12
    g = ob.vertex_groups.new(name="pin"); g.add(list(range(NT * 2)), 1, 'REPLACE')
    m = ob.modifiers.new("Cloth", 'CLOTH'); st = m.settings
    st.quality = 7; st.mass = .35; st.tension_stiffness = 18; st.compression_stiffness = 14; st.shear_stiffness = 6
    st.bending_stiffness = .9; st.air_damping = 2.0; st.tension_damping = 8; st.vertex_group_mass = "pin"; st.pin_stiffness = 1
    m.collision_settings.collision_quality = 3; m.collision_settings.distance_min = .006; m.collision_settings.use_self_collision = False
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; m.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); p = co(ob.evaluated_get(dg).to_mesh()).copy()
    ob.modifiers.clear(); ob.vertex_groups.clear(); sc.frame_set(1)
    for c in colliders: c.modifiers.remove(c.modifiers["Collision"])
    set_co(ob.data, p); relax(ob, 3, .4)
    if cache: np.save(cache, co(ob.data).astype(np.float32))
    relax(ob, 6, .45); return outward(ob)


def fur(pon):
    """Shearling lapel: a thick puffy band lying on the draped cloth along the neckline."""
    v = co(pon.data).reshape(NS, NT, 3); n = normals(pon.data).reshape(NS, NT, 3)
    th = -math.pi + TAU * np.arange(NT) / NT; R = []; m = 15
    wid = .082 + .030 * np.exp(-((np.abs(th) - .75) / .6) ** 2) - .05 * np.exp(-(th / .13) ** 2)
    arc = np.r_[np.zeros((1, NT)), np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=2), axis=0)]
    def at(sd):
        P = np.empty((NT, 3)); Q = np.empty((NT, 3))
        for i in range(NT):
            for a in range(3): P[i, a] = np.interp(sd[i], arc[:, i], v[:, i, a]); Q[i, a] = np.interp(sd[i], arc[:, i], n[:, i, a])
        for _ in range(3): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4; Q = (np.roll(Q, 1, 0) + 2 * Q + np.roll(Q, -1, 0)) / 4
        return P, Q / np.linalg.norm(Q, axis=1)[:, None]
    for k in range(m):
        t = k / (m - 1); a = math.pi * t
        P, Q = at(wid * t); h = .002 + .022 * math.sin(a) ** .55
        R.append(P + Q * h + (np.array([0, 0, .010]) * math.cos(a / 2) if k < 4 else 0))
    R.insert(0, R[0] * 1.0 + np.array([0, 0, -.022])); m += 1
    uv = np.c_[np.tile(np.arange(NT) / NT * 6, m), np.repeat(np.linspace(0, .5, m), NT)]
    ob = mesh("Fur", np.concatenate(R), grid(m, NT), uv)
    s = ob.modifiers.new("s", 'SUBSURF'); s.levels = s.render_levels = 1; apply(ob)
    outward(ob); p = co(ob.data); q = normals(ob.data); d = np.array([.008 * noise.multi_fractal(V(x) * 42, 1, 2, 3) + .005 * noise.noise(V(x) * 95) for x in p])
    set_co(ob.data, p + q * d[:, None]); return outward(ob)


def apply(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data; ob.modifiers.clear(); ob.data = me; me.name = ob.name; bpy.data.meshes.remove(old)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
