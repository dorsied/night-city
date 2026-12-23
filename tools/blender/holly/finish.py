"""Joins the parts, packs atlases, paints them, skins everything and adds lashes and eyes."""
import bpy, math, os, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from body import co, set_co, activate
import cloth, skin, paint
from geo import Geo, spline


def link_uv(ob, name="Atlas"):
    if name not in ob.data.uv_layers: ob.data.uv_layers.new(name=name)
    return ob.data.uv_layers[name]


def lashes(body, eyes):
    """Reads the lid edge by ray casting, then lays a tapered lash band with an outer flick."""
    dg = bpy.context.evaluated_depsgraph_get(); bb = BVHTree.FromObject(body, dg); g = Geo()
    for e in eyes:
        v = co(e.data); c = (v.min(0) + v.max(0)) / 2; r = (v[:, 0].max() - v[:, 0].min()) / 2; be = BVHTree.FromObject(e, dg); s = 1 if c[0] > 0 else -1
        up, lo = [], []
        for x in np.linspace(-.98, .98, 27) * r:
            open_ = []
            for z in np.linspace(-.9, .9, 121) * r:
                o = V((c[0] + s * x, -1, c[2] + z)); a = bb.ray_cast(o, V((0, 1, 0)))[0]; b = be.ray_cast(o, V((0, 1, 0)))[0]
                if b is not None and (a is None or b.y < a.y): open_.append((z, b.y))
            if open_: up.append((c[0] + s * x, open_[-1][1], c[2] + open_[-1][0])); lo.append((c[0] + s * x, open_[0][1], c[2] + open_[0][0]))
        up, lo = np.array(up), np.array(lo); d = np.array([s, 0, 0])
        P = np.vstack([up + (0, -.0016, .0004), up[-1] + d * .0030 + (0, .0005, .0014), up[-1] + d * .0064 + (0, .0030, .0040)]); P = spline(P[::2] if len(P) % 2 else np.vstack([P[:1], P[1::2]]), 26)
        t = np.linspace(0, 1, 26); g.tube(P, .0005 + .0021 * np.sin(np.pi * np.clip(t * .62 + .06, 0, 1)) ** 1.2 * (1 - cloth.smooth(.80, 1, t)), 6, .8)
        P = spline((lo + (0, -.0004, -.0001))[len(lo) // 3::2], 14); g.tube(P, .00034, 5)
    return g.make("Lashes")


def skin_uv(ob):
    """Packs the needed UDIM tiles of the base mesh: heads large, arms, hands and torso small."""
    slots = {(0, 0): (0, .5, .5), (0, 2): (.5, .5, .5)}; small = [(2, 0), (2, 2), (3, 0), (3, 2), (0, 1), (0, 3), (1, 1), (1, 3)]
    for i, t in enumerate(small): slots[t] = ((i % 4) * .25, .25 - (i // 4) * .25, .25)
    me = ob.data; uv = np.empty(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); out = np.zeros_like(uv); lost = set()
    for p in me.polygons:
        q = uv[p.loop_start:p.loop_start + p.loop_total]; t = tuple(np.floor(q.mean(0)).astype(int))
        if t not in slots: lost.add(t); continue
        x, y, s = slots[t]; out[p.loop_start:p.loop_start + p.loop_total] = (q - t) * s + (x, y)
    print("SKIN tiles left out", lost); link_uv(ob).data.foreach_set("uv", out.ravel())


def keep_faces(ob, keep):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(keep[v.index] for v in f.verts)], context='FACES'); bm.to_mesh(ob.data); bm.free()


def decimate(ob, ratio):
    m = ob.modifiers.new("d", 'DECIMATE'); m.ratio = ratio; cloth.apply(ob)


def smart_uv(ob, margin=.0025):
    link_uv(ob); ob.data.uv_layers.active = ob.data.uv_layers["Atlas"]; activate(ob)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=margin, area_weight=.3, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def scale_uv(ob, box):
    l = ob.data.uv_layers["Atlas"]; uv = np.empty(len(l.data) * 2); l.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    l.data.foreach_set("uv", (uv * (box[2], box[3]) + (box[0], box[1])).ravel())


def join(name, obs):
    activate(obs[0], obs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o


def tag(ob):
    m = bpy.data.materials.get("p_" + ob.name.split(".")[0]) or bpy.data.materials.new("p_" + ob.name.split(".")[0]); ob.data.materials.clear(); ob.data.materials.append(m)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))


def transfer(ob, tree, W, names, spread=0.0, drop=(), it=0):
    """Weights from the nearest body point, optionally smoothed along the surface."""
    p = co(ob.data); d, i = tree.query(p, k=6); w = 1 / (d + .004); X = (W[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    for n, to in drop: X[:, names.index(to)] += X[:, names.index(n)]; X[:, names.index(n)] = 0
    if it:
        import scipy.sparse as sp
        e = skin.edges_of(ob.data); n = len(p); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        for _ in range(it): X = .5 * X + .5 * (A @ X)
    X[X < .015] = 0; t = np.sort(X, 1)[:, -4][:, None]; X[X < t] = 0
    empty = X.sum(1) < 1e-6
    if empty.any(): print("no weights near", int(empty.sum()), "vertices of", ob.name, "- using hips"); X[empty, names.index("hips")] = 1
    return X / X.sum(1, keepdims=True)
