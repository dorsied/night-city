"""Shared helpers for the Chiro Moon PS1-style asset scripts (bpy module)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

PAL = {  # from the palette sheet
    "pink": (0xE2, 0x58, 0xB7), "mint": (0x8F, 0xEB, 0xDC),
    "lav": (0xAC, 0x9A, 0xCC), "deep": (0x3B, 0x27, 0x62),
}

def srgb_to_lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

rng = np.random.default_rng(7)

def noise(w, h, scale=1.0):
    return rng.random((h, w)) * scale

def to_image(name, arr):
    """arr: HxWx3 uint8 (top row first). Returns a packed bpy image."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = arr[::-1].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    img.alpha_mode = 'NONE'
    return img

def make_mat(name, img=None, color=(1, 1, 1), emit=0.0, emit_img=False, rough=0.9, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = 'Closest'
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if emit > 0 and emit_img:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*[float(x) for x in srgb_to_lin(np.array(color, float))], 1)
    if emit > 0:
        if not emit_img:
            bsdf.inputs["Emission Color"].default_value = (*[float(x) for x in srgb_to_lin(np.array(color, float))], 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


class Builder:
    """Accumulates boxes/cylinders into one bmesh with per-face material and UV rules."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []
        self.groups = {}   # face index -> vertex group name (for rigid skinning)
        self.vgroup_of_vert = {}

    def mat_index(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _finish_faces(self, faces, mat, uvmode, tile, group):
        mi = self.mat_index(mat)
        for f in faces:
            f.material_index = mi
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            u_ax, v_ax = [(1, 2), (0, 2), (0, 1)][ax]
            coords = [(l.vert.co[u_ax], l.vert.co[v_ax]) for l in f.loops]
            # keep texture upright & not mirrored on the visible side
            flip = (ax == 0 and n[0] < 0) or (ax == 1 and n[1] > 0) or (ax == 2 and n[2] < 0)
            if uvmode == "fit":
                us = [c[0] for c in coords]; vs = [c[1] for c in coords]
                u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
                for l, (u, v) in zip(f.loops, coords):
                    uu = (u - u0) / max(u1 - u0, 1e-6); vv = (v - v0) / max(v1 - v0, 1e-6)
                    l[self.uv].uv = (1 - uu if flip else uu, vv)
            else:
                for l, (u, v) in zip(f.loops, coords):
                    l[self.uv].uv = ((-u if flip else u) / tile, v / tile)
            if group:
                for v in f.verts:
                    self.vgroup_of_vert[v] = group

    def box(self, center, size, mat, uvmode="world", tile=2.0, rot_z=0.0, group=None, faces_mat=None):
        """Axis box. faces_mat: optional dict {'-y': (mat, uvmode)} to override one side."""
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Diagonal((*size, 1))
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        self.bm.normal_update()
        plain = []
        for f in faces:
            key = None
            n = f.normal
            for k, vec in {"-y": (0, -1, 0), "+y": (0, 1, 0), "-x": (-1, 0, 0), "+x": (1, 0, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}.items():
                if n.dot(Vector(vec)) > 0.9:
                    key = k
            if faces_mat and key in faces_mat:
                fm, um = faces_mat[key]
                self._finish_faces([f], fm, um, tile, group)
            else:
                plain.append(f)
        self._finish_faces(plain, mat, uvmode, tile, group)
        return faces

    def cyl(self, base, radius, height, mat, segs=8, r_top=None, uvmode="world", tile=1.0, group=None,
            cap=True, scale_xy=(1, 1), rot=None):
        r_top = radius if r_top is None else r_top
        res = bmesh.ops.create_cone(self.bm, cap_ends=cap, cap_tris=False, segments=segs,
                                    radius1=radius, radius2=r_top, depth=height)
        verts = res["verts"]
        m = Matrix.Translation(base) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((scale_xy[0], scale_xy[1], 1, 1)) @ Matrix.Translation((0, 0, height / 2))
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)
        self.bm.normal_update()
        faces = list({f for v in verts for f in v.link_faces})
        self._cyl_uv(faces, mat, segs, group)
        return faces

    def _cyl_uv(self, faces, mat, segs, group):
        mi = self.mat_index(mat)
        cen = Vector((0, 0, 0))
        allv = {v for f in faces for v in f.verts}
        for v in allv: cen += v.co
        cen /= max(len(allv), 1)
        zs = [v.co.z for v in allv]; z0, z1 = min(zs), max(zs)
        for f in faces:
            f.material_index = mi
            side = abs(f.normal.z) < 0.7
            for l in f.loops:
                p = l.vert.co
                if side:
                    a = math.atan2(p.y - cen.y, p.x - cen.x) / (2 * math.pi) + 0.5
                    l[self.uv].uv = (a, (p.z - z0) / max(z1 - z0, 1e-6))
                else:
                    l[self.uv].uv = (0.5 + (p.x - cen.x), 0.5 + (p.y - cen.y))
            # fix seam wrap
            if side:
                us = [l[self.uv].uv[0] for l in f.loops]
                if max(us) - min(us) > 0.5:
                    for l in f.loops:
                        if l[self.uv].uv[0] < 0.5:
                            l[self.uv].uv = (l[self.uv].uv[0] + 1, l[self.uv].uv[1])
            if group:
                for v in f.verts: self.vgroup_of_vert[v] = group

    def sphere(self, center, radius, mat, segs=8, rings=6, scale=(1, 1, 1), group=None, uvmode="sphere", cut_below=None):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius)
        verts = res["verts"]
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*scale, 1)), verts=verts)
        self.bm.normal_update()
        faces = list({f for v in verts for f in v.link_faces})
        if cut_below is not None:
            kill = [f for f in faces if all(v.co.z < cut_below for v in f.verts)]
            bmesh.ops.delete(self.bm, geom=kill, context='FACES')
            faces = [f for f in faces if f.is_valid]
        mi = self.mat_index(mat)
        for f in faces:
            f.material_index = mi
            for l in f.loops:
                p = l.vert.co - Vector(center)
                a = math.atan2(p.x, -p.y) / (2 * math.pi) + 0.5   # u=0.5 faces -Y (front)
                l[self.uv].uv = (a, 0.5 + p.z / (2 * radius * scale[2]))
            us = [l[self.uv].uv[0] for l in f.loops]
            if max(us) - min(us) > 0.5:
                for l in f.loops:
                    if l[self.uv].uv[0] < 0.5:
                        l[self.uv].uv = (l[self.uv].uv[0] + 1, l[self.uv].uv[1])
            if group:
                for v in f.verts: self.vgroup_of_vert[v] = group
        return faces

    def finish(self, collection=None):
        me = bpy.data.meshes.new(self.name)
        groups = sorted(set(self.vgroup_of_vert.values()))
        vg_index = {}
        # record groups per vert index before to_mesh
        self.bm.verts.index_update()
        per_vert = {v.index: self.vgroup_of_vert.get(v) for v in self.bm.verts}
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        for g in groups:
            vg_index[g] = ob.vertex_groups.new(name=g)
        for vi, g in per_vert.items():
            if g:
                vg_index[g].add([vi], 1.0, 'REPLACE')
        for p in me.polygons:
            p.use_smooth = False
        return ob


def export_glb(path, objects=None, animations=False):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False,
                              export_apply=True, export_animations=animations,
                              export_image_format='AUTO', export_yup=True,
                              export_vertex_color='ACTIVE')
