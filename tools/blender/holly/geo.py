"""Small modelling helpers: smooth lofts and joined parts."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector as V, Matrix, noise
TAU = 2 * math.pi


def spline(P, n, closed=False):
    """Centripetal-ish Catmull-Rom through P (m, k) resampled to n points."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); d = np.linalg.norm(np.diff(P, axis=0), axis=1); t = np.r_[0, np.cumsum(np.maximum(d, 1e-6) ** .5)]
    return CubicSpline(t, P)(np.linspace(0, t[-1], n))


class Geo:
    def __init__(s): s.v, s.f, s.uv = [], [], []

    def add(s, v, f, uv):
        b = len(s.v); s.v += [tuple(map(float, x)) for x in v]; s.uv += [tuple(map(float, x)) for x in uv]
        s.f += [tuple(b + i for i in q) for q in f]; return s

    def loft(s, rings, closed=True, cap=(True, True), scale=1.0):
        R = [np.asarray(r, float) for r in rings]; n = len(R[0]); m = len(R); v = np.concatenate(R)
        l = np.r_[0, np.cumsum([np.linalg.norm(R[i + 1].mean(0) - R[i].mean(0)) + 1e-4 for i in range(m - 1)])]
        w = max(np.linalg.norm(np.diff(np.vstack([r, r[:1]]), axis=0), axis=1).sum() for r in R)
        uv = [(c / n * w * scale, l[r] * scale) for r in range(m) for c in range(n)]
        f = [(r * n + c, r * n + (c + 1) % n, (r + 1) * n + (c + 1) % n, (r + 1) * n + c) for r in range(m - 1) for c in range(n if closed else n - 1)]
        if closed and cap[0]: f.append(tuple(range(n - 1, -1, -1)))
        if closed and cap[1]: f.append(tuple((m - 1) * n + i for i in range(n)))
        return s.add(v, f, uv)

    def tube(s, path, radius, n=10, flat=1.0, cap=(True, True)):
        """Round or flattened tube with parallel-transported frames. radius: scalar or per point."""
        P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        r = np.broadcast_to(radius, (len(P),)); u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); R = []
        for i in range(len(P)):
            u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u)
            R.append([P[i] + r[i] * (math.cos(TAU * k / n) * u + flat * math.sin(TAU * k / n) * w) for k in range(n)])
        return s.loft(R, cap=cap)

    def box(s, c, ax, half, bevel=.15):
        """Rounded box: ax is a 3x3 of axes, half the half sizes."""
        ax = np.asarray(ax, float); R = []
        for z, k in ((-1, 1 - bevel), (-1 + bevel, 1), (1 - bevel, 1), (1, 1 - bevel)):
            q = [(1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7), (-.7, -1), (.7, -1), (1, -.7)]
            R.append([np.asarray(c) + ax[0] * x * half[0] * k + ax[1] * y * half[1] * k + ax[2] * z * half[2] for x, y in q])
        return s.loft(R)

    def make(s, name, sub=0, angle=None):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); l = me.uv_layers.new(name="UVMap")
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); l.data.foreach_set("uv", np.array(s.uv)[li].ravel())
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if sub: m = ob.modifiers.new("s", 'SUBSURF'); m.levels = m.render_levels = sub; import cloth; cloth.apply(ob)
        if angle:
            ob.data.set_sharp_from_angle(angle=math.radians(angle))
        return ob


def oval(c, ax, ay, rx, ry, n=20, ex=2.0, fn=None):
    out = []
    for i in range(n):
        t = TAU * i / n; a, b = math.cos(t), math.sin(t); k = fn(t) if fn else 1
        out.append(np.asarray(c, float) + np.asarray(ax, float) * math.copysign(abs(a) ** (2 / ex), a) * rx * k + np.asarray(ay, float) * math.copysign(abs(b) ** (2 / ex), b) * ry * k)
    return np.array(out)
