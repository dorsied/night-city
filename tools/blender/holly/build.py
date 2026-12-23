"""Builds Holly in the painterly art direction and exports her for Godot.

    blender --background --python tools/blender/holly/build.py -- [--renders]
    python tools/blender/holly/build.py -- [--renders]        (with the bpy pip module)

Needs numpy, scipy and Pillow. Takes about two minutes; the first run after deleting
poncho_drape.npy also simulates the poncho (about a minute more).
"""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
import anim, body, cloth, finish, gear, materials, paint, skin

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..")); MODELS = os.path.join(ROOT, "assets", "models")
TEX = os.path.join(MODELS, "characters", "holly"); SIZE = 2048
HANDS = ("hand", "fingers", "fingertips", "thumb", "thumbtip")
DECIMATE = {"Fur": .32, "Poncho": .75, "Hair": .8, "Boot.L": .55, "Boot.R": .55, "HatBrim": .5, "HatCrown": .6, "Pants": .8, "Shirt": .5}
RIGID = {"head": ("HatCrown", "HatBrim", "HatBand", "Hair", "Lashes"), "thigh.R": ("ThighStrap",),
         "hips": ("Holster", "Cartridges", "Loops", "Buckles", "Revolver", "Grip")}


def model():
    rig, skin_ob, *eyes = body.build(); names = [b.name for b in rig.data.bones]; W = skin.read(skin_ob, names)
    pants = cloth.pants(skin_ob, names, W, rig); cloth.shirt(skin_ob, names, W, rig); cloth.collar(skin_ob)
    hull = cloth.collider(skin_ob); poncho = cloth.poncho([hull], skin_ob, cache=os.path.join(HERE, "poncho_drape.npy")); bpy.data.objects.remove(hull)
    cloth.fur(poncho)
    top = rig.data.bones["head"].tail_local; hat_line = (0, top.y, top.z - .040)
    gear.hat(hat_line); gear.hair(skin_ob, hat_line); gear.boots(rig); gear.gunbelt(pants, rig); finish.lashes(skin_ob, eyes)
    return rig, skin_ob, eyes, names, W


def weigh(rig, skin_ob, names, W):
    D = bpy.data.objects; tree = cKDTree(body.co(skin_ob.data)); grp = lambda *a: [n for n in names if n.split(".")[0] in a]
    legs = [(n, "hips") for n in grp("thigh", "shin", "foot")]; hands = [(n, "forearm." + n[-1]) for n in grp(*HANDS)]
    for n, drop, it in (("Pants", [(x, "hips") for x in grp("upper_arm", "forearm", *HANDS)], 2), ("Shirt", hands, 1),
                        ("ShirtCollar", [(x, "chest") for x in grp("upper_arm", "forearm", "neck", "head")] + legs, 8),
                        ("Poncho", legs + hands, 14), ("Fur", legs + hands + [("neck", "chest"), ("head", "chest")], 12), ("Belt", legs + [("spine", "hips")], 0)):
        skin.assign(D[n], names, finish.transfer(D[n], tree, W, names, drop=drop, it=it), rig)
    for bone, parts in RIGID.items():
        for n in parts:
            X = np.zeros((len(D[n].data.vertices), len(names))); X[:, names.index(bone)] = 1; skin.assign(D[n], names, X, rig)
    for s in "LR":
        for n in (f"Boot.{s}", f"Sole.{s}"):
            z = body.co(D[n].data)[:, 2]; k = cloth.smooth(.09, .14, z); X = np.zeros((len(z), len(names)))
            X[:, names.index(f"shin.{s}")] = k; X[:, names.index(f"foot.{s}")] = 1 - k; skin.assign(D[n], names, X, rig)
    # skin that clothes, hat or hair always cover is removed
    v = body.co(skin_ob.data); arm = sum(W[:, names.index(n)] for n in grp("forearm", *HANDS)); th = np.arctan2(v[:, 0], -(v[:, 1] + .01))
    fc = np.empty(len(v) * 3); skin_ob.data.attributes["face_co"].data.foreach_get("vector", fc); fc = fc.reshape(-1, 3)
    keep = ((v[:, 2] > cloth.neckline(th) - .10) & (v[:, 2] >= 1.30)) | (arm > .25)
    finish.keep_faces(skin_ob, keep & ~((fc[:, 2] > 1.585) | ((fc[:, 1] > .02) & (fc[:, 2] > 1.52))))


def assemble(rig, skin_ob):
    D = bpy.data.objects
    for n, r in DECIMATE.items(): finish.decimate(D[n], r)
    parts = [o for o in D if o.type == 'MESH' and not o.name.startswith("base_eye")]
    for o in parts: finish.tag(o)
    finish.skin_uv(skin_ob); wear = ("Poncho", "Fur", "Pants", "Shirt", "ShirtCollar")
    clothes = finish.join("Holly_Clothes", [D[n] for n in wear])
    kit = finish.join("Holly_Gear", [D["HatCrown"]] + [o for o in D if o.type == 'MESH' and o not in (skin_ob, clothes, D["HatCrown"]) and not o.name.startswith("base_eye")])
    for o in (clothes, kit):
        finish.smart_uv(o)
        if not any(m.type == 'ARMATURE' for m in o.modifiers): o.modifiers.new("Armature", 'ARMATURE').object = rig
    skin_ob.name = skin_ob.data.name = "Holly_Skin"; return skin_ob, clothes, kit


def dress(ob, name, img):
    """Final material with the painted atlas; the atlas UVs become the only UV map."""
    path = os.path.join(TEX, f"{name}.png"); paint.save(name, img, path); m = bpy.data.materials.new(name); t = m.node_tree
    b = t.nodes["Principled BSDF"]; i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images[name]; t.links.new(i.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85; b.inputs["Specular IOR Level"].default_value = .2
    me = ob.data; me.materials.clear(); me.materials.append(m); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    for l in [l for l in me.uv_layers if l.name != "Atlas"]: me.uv_layers.remove(l)
    if "face_co" in me.attributes: me.attributes.remove(me.attributes["face_co"])


def paint_all(rig, skin_ob, obs, eyes):
    vs, fs = [], []
    for o in (*obs, *eyes): k = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [[k + i for i in p.vertices] for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(vs, fs); eye = list(skin_ob["eye"]); hy = rig.data.bones["head"].tail_local.y
    for o, n in zip(obs, ("holly_skin", "holly_clothes", "holly_gear")): dress(o, n, materials.paint_atlas(o, SIZE, bvh, eye, hy)); print("painted", n, flush=True)
    for e in eyes:                                                                        # planar projection from the front
        me = e.data; v = body.co(me); c = (v.min(0) + v.max(0)) / 2; q = (v - c) / ((v[:, 0].max() - v[:, 0].min()) / 2); d = q[:, [0, 2]]
        uv = np.where(q[:, 1:2] < .2, d, d / np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6) * .99) * .5 + .5
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); (me.uv_layers.get("Atlas") or me.uv_layers.new(name="Atlas")).data.foreach_set("uv", uv[li].ravel())
    ob = finish.join("Holly_Eyes", eyes); dress(ob, "holly_eye", paint.eye_tex()); return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(TEX, exist_ok=True)
    rig, skin_ob, eyes, names, W = model(); weigh(rig, skin_ob, names, W); obs = assemble(rig, skin_ob); ob = paint_all(rig, skin_ob, obs, eyes)
    anim.idle(rig, [obs[2]]); print("triangles", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (*obs, ob)})
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rig, *obs, ob): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "characters", "holly.glb"), export_format='GLB', use_selection=True, export_yup=True, export_animations=True,
                              export_animation_mode='ACTIONS', export_image_format='NONE', export_materials='EXPORT', export_extras=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, "source", "holly.blend"), compress=True)


if __name__ == "__main__": main()
