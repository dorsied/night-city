"""Bone-heat style skin weights: every vertex is pulled to its nearest bone (distance over limb
radius) and the result is diffused along the surface."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl

RADIUS = {"hips": .135, "spine": .125, "chest": .125, "neck": .055, "head": .10, "shoulder": .055, "upper_arm": .042, "forearm": .036,
          "hand": .034, "fingers": .032, "fingertips": .032, "thumb": .014, "thumbtip": .013, "thigh": .085, "shin": .055, "foot": .045}


def seg(v, a, b):
    d = b - a; t = np.clip((v - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(v - (a + t[:, None] * d), axis=1)


def weights(v, edges, bones, heat=6e-3):
    """bones: name -> (head, tail). Returns names and an (n, bones) array."""
    names = list(bones); D = np.empty((len(v), len(names)))
    for i, n in enumerate(names):
        a, b = (np.array(p, float) for p in bones[n]); d = seg(v, a, b)
        base = n.split(".")[0]
        if base == "hips":
            c = (a + b) / 2; c[2] = a[2] - .01; d = np.minimum(d, seg(v, c - (.07, 0, 0), c + (.07, 0, 0)))
        if base == "chest":
            c = a * .4 + b * .6; d = np.minimum(d, seg(v, c - (.05, .02, 0), c + (.05, -.02, 0)))
        if n.endswith(".L"): d = d + np.where(v[:, 0] < -.004, 1, 0)
        if n.endswith(".R"): d = d + np.where(v[:, 0] > .004, 1, 0)
        D[:, i] = d / RADIUS[base]
    near = D.argmin(1); dist = np.maximum(D.min(1), .25)
    n = len(v); i, j = edges.T; l = np.linalg.norm(v[i] - v[j], axis=1)
    A = sp.coo_matrix((np.r_[1 / l, 1 / l], (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr()
    area = np.asarray(sp.coo_matrix((np.r_[l, l], (np.r_[i, j], np.zeros(2 * len(l), int))), (n, 1)).todense())[:, 0]
    H = area / dist ** 2 / heat                                       # low heat = tight weights
    L = sp.diags(np.asarray(A.sum(1)).ravel() + H) - A
    P = np.zeros_like(D); P[np.arange(n), near] = H
    W = np.clip(sl.splu(L.tocsc()).solve(P), 0, None)
    W[W < .02] = 0
    top = np.sort(W, 1)[:, -4][:, None]; W[W < top] = 0
    return names, W / W.sum(1, keepdims=True)


def edges_of(me):
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); return e.reshape(-1, 2)


def assign(ob, names, W, rig):
    ob.vertex_groups.clear()
    for k, n in enumerate(names):
        idx = np.nonzero(W[:, k])[0]
        if len(idx) == 0: continue
        g = ob.vertex_groups.new(name=n)
        for i in idx: g.add([int(i)], float(W[i, k]), 'REPLACE')
    if ob.parent != rig: ob.parent = rig
    if not any(m.type == 'ARMATURE' for m in ob.modifiers): ob.modifiers.new("Armature", 'ARMATURE').object = rig


def read(ob, names):
    W = np.zeros((len(ob.data.vertices), len(names))); m = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in m: W[v.index, m[g.group]] = g.weight
    return W
