"""Loads the CC0 base body, shapes the face, rigs it (Mika's bone names plus thumb and finger
bones) and moves it to the proportions measured from Holly's front reference."""
import bpy, os, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import face, skin

HERE = os.path.dirname(os.path.abspath(__file__))
S = {"hips": ((0, 0, .90), (0, -.01, 1.0)), "spine": ((0, -.01, 1.0), (0, -.02, 1.13)),
     "chest": ((0, -.02, 1.13), (0, .005, 1.355)), "neck": ((0, .005, 1.355), (0, -.035, 1.445)),
     "head": ((0, -.035, 1.445), (0, -.035, 1.642)),
     "shoulder.L": ((.02, -.02, 1.335), (.150, .010, 1.312)),
     "upper_arm.L": ((.150, .010, 1.312), (.240, .032, 1.055)), "forearm.L": ((.240, .032, 1.055), (.338, -.030, .868)),
     "hand.L": ((.338, -.030, .868), (.378, -.055, .787)), "fingers.L": ((.378, -.055, .787), (.398, -.065, .745)),
     "fingertips.L": ((.398, -.065, .745), (.413, -.07, .700)),
     "thumb.L": ((.338, -.062, .835), (.347, -.095, .797)), "thumbtip.L": ((.347, -.095, .797), (.350, -.117, .768)),
     "thigh.L": ((.088, 0, .865), (.102, -.004, .468)), "shin.L": ((.102, -.004, .468), (.124, .030, .080)),
     "foot.L": ((.124, .030, .080), (.140, -.09, .018))}
PARENT = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "shoulder": "chest", "upper_arm": "shoulder",
          "forearm": "upper_arm", "hand": "forearm", "fingers": "hand", "fingertips": "fingers", "thumb": "hand",
          "thumbtip": "thumb", "thigh": "hips", "shin": "thigh", "foot": "shin"}
# length and thickness factors, measured from Holly_front: ~9.4 heads tall, crotch at 0.54 of the height
SCALE = {"hips": (.95, .90), "spine": (.92, .88), "chest": (.90, .88), "neck": (1.0, .86), "head": (.86, .86),
         "shoulder": (.88, .88), "upper_arm": (1.02, .90), "forearm": (1.04, .90), "hand": (.92, .90), "fingers": (.95, .9),
         "fingertips": (.95, .9), "thumb": (.92, .9), "thumbtip": (.92, .9), "thigh": (1.19, .88), "shin": (1.19, .90),
         "foot": (.92, .92)}
base = lambda n: n.split(".")[0]


def activate(o, others=()):
    bpy.ops.object.select_all(action='DESELECT')
    for x in others: x.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o


def co(me):
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)


def set_co(me, a): me.vertices.foreach_set("co", np.asarray(a, float).ravel()); me.update()


def rest_from_pose(rig, meshes):
    """Bakes the current pose into the meshes and makes it the rest pose."""
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh(); a = co(me).copy(); o.evaluated_get(dg).to_mesh_clear(); set_co(o.data, a)
    activate(rig); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()


def build():
    C = bpy.context.scene.collection
    names = ["base_body", "base_eye.L", "base_eye.R"]
    with bpy.data.libraries.load(os.path.join(HERE, "holly_base_female.blend")) as (a, b): b.objects = list(names)
    for n in names: C.objects.link(bpy.data.objects[n])
    body, el, er = (bpy.data.objects[n] for n in names)
    bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    fy = lambda x, z: bvh.ray_cast(V((x, -1, z)), V((0, 1, 0)))[0].y
    v, ce, r = face.shape(co(body.data), fy); set_co(body.data, v)
    at = body.data.attributes.new("face_co", 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set("vector", v.astype(np.float32).ravel())
    body["eye"] = [float(x) for x in ce[0]]; body["eye_r"] = float(r)
    for e, c, s in ((el, ce[0], 1), (er, ce[1], -1)):
        set_co(e.data, (co(e.data) - face.EYE * (s, 1, 1)) * face.EYE_SCALE + c)
    for o in (body, el, er): o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))

    ad = bpy.data.armatures.new("Rig"); rig = bpy.data.objects.new("Holly_Rig", ad); C.objects.link(rig)
    activate(rig); bpy.ops.object.mode_set(mode='EDIT')
    full = {}
    for n, (h, t) in S.items():
        full[n] = (V(h), V(t))
        if n.endswith(".L"): full[n[:-1] + "R"] = (V((-h[0], h[1], h[2])), V((-t[0], t[1], t[2])))
    for n, (h, t) in full.items():
        b = ad.edit_bones.new(n); b.head, b.tail, b.roll = h, t, 0
    for n in full:
        p = PARENT.get(base(n))
        if p:
            q = p if p in full else p + n[-2:]
            ad.edit_bones[n].parent = ad.edit_bones[q]
            ad.edit_bones[n].use_connect = (ad.edit_bones[n].head - ad.edit_bones[q].tail).length < 1e-5
    bpy.ops.object.mode_set(mode='OBJECT')
    names_, W = skin.weights(co(body.data), skin.edges_of(body.data), {b.name: (b.head_local, b.tail_local) for b in ad.bones})
    skin.assign(body, names_, W, rig)
    for e in (el, er):
        e.parent = rig; g = e.vertex_groups.new(name="head"); g.add(range(len(e.data.vertices)), 1, 'REPLACE')
        e.modifiers.new("Armature", 'ARMATURE').object = rig
    for b in ad.bones: b.inherit_scale = 'NONE'
    for pb in rig.pose.bones:
        l, w = SCALE[base(pb.name)]; pb.scale = (w, l, w)
    bpy.context.view_layer.update()
    rest_from_pose(rig, [body, el, er])
    for b in ad.bones: b.inherit_scale = 'FULL'
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    lift = 0.028 - co(body.data)[:, 2].min()                      # boot heel height
    for o in (body, el, er): o.data.transform(Matrix.Translation((0, 0, lift)))
    ad.transform(Matrix.Translation((0, 0, lift))); bpy.context.view_layer.update()
    return rig, body, el, er
