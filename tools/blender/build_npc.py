import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
from PIL import Image, ImageDraw
from common import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
SRC = os.path.join(OUT, "source")

reset()
R = np.random.default_rng(5)

def tex(w, h, c, n=14):
    a = np.zeros((h, w, 3), float); a[:] = c
    a += ((R.random((h, w)) - 0.5) * n)[..., None]
    return a
def img(name, a): return to_image(name, np.clip(a, 0, 255).astype(np.uint8))

SKIN = (238, 204, 196)
skin = tex(8, 8, SKIN, 6)
# face: u wraps 360 deg (front = u 0.5), v bottom->top of the head sphere
face = tex(64, 32, SKIN, 6)
deep, pink, mint, lav = PAL["deep"], PAL["pink"], PAL["mint"], PAL["lav"]
for cx in (27, 36):                       # eyes
    face[13:17, cx - 2:cx + 2] = deep
    face[13, cx - 2:cx + 2] = (20, 10, 30)   # lash line
    face[14, cx - 1] = mint                   # catchlight
    face[12, cx - 3:cx + 3] = (60, 40, 70)    # brow-ish shadow
face[17:19, 23:26] = mix(SKIN, pink, 0.45); face[17:19, 38:41] = mix(SKIN, pink, 0.45)  # blush
face[21, 30:34] = mix(pink, deep, 0.2)                                             # lips
face[19, 31:33] = mix(SKIN, (150, 110, 110), 0.4)                                  # nose shadow
hair = tex(16, 16, deep, 10)
for x in range(0, 16, 3): hair[:, x] = mix(deep, lav, 0.35)
jacket = tex(32, 32, mint, 16)
jacket[:, 7:9] = mix(mint, deep, 0.5)                   # zipper (front, u=0.25)
jacket[8:13, 2:6] = pink                                 # chest patch
jacket[-3:, :] = mix(mint, deep, 0.25)                   # hem band
sleeve = tex(16, 16, mint, 16); sleeve[:2, :] = mix(mint, deep, 0.25)
top = tex(8, 8, deep, 8)
skirt = tex(32, 16, pink, 14)
skirt[:, ::4] = mix(pink, deep, 0.35)                    # pleats
skirt[-2:, :] = mix(pink, (255, 255, 255), 0.4)          # hem stripe (bottom rows)
socks = tex(16, 16, deep, 8); socks[1:3, :] = lav
shoes = tex(16, 16, (30, 22, 40), 8); shoes[-5:, :] = lav
bag = tex(16, 16, pink, 14); bag[6:8, :] = mix(pink, deep, 0.4)
ears = tex(8, 8, pink, 8)

M = dict(skin=make_mat("Skin", img("tx_skin", skin)), face=make_mat("Face", img("tx_face", face)),
         hair=make_mat("Hair", img("tx_hair", hair)), jacket=make_mat("Jacket", img("tx_jacket", jacket)),
         sleeve=make_mat("Sleeve", img("tx_sleeve", sleeve)), top=make_mat("Top", img("tx_top", top)),
         skirt=make_mat("Skirt", img("tx_skirt", skirt)), socks=make_mat("Socks", img("tx_socks", socks)),
         shoes=make_mat("Shoes", img("tx_shoes", shoes)), bag=make_mat("Bag", img("tx_bag", bag)),
         ears=make_mat("CatEars", img("tx_ears", ears)))

# --- skeleton layout (Blender: Z up, character faces -Y, her left = +X) --------
J = {
    "hips": ((0, 0, 0.92), (0, 0, 1.04)), "spine": ((0, 0, 1.04), (0, 0, 1.2)),
    "chest": ((0, 0, 1.2), (0, 0, 1.42)), "neck": ((0, 0, 1.42), (0, 0, 1.5)),
    "head": ((0, 0, 1.5), (0, 0, 1.78)),
}
for s, x in (("L", 1), ("R", -1)):
    J[f"upper_arm.{s}"] = ((0.17 * x, 0, 1.38), (0.22 * x, 0.01, 1.13))
    J[f"forearm.{s}"] = ((0.22 * x, 0.01, 1.13), (0.25 * x, -0.02, 0.9))
    J[f"hand.{s}"] = ((0.25 * x, -0.02, 0.9), (0.26 * x, -0.03, 0.8))
    J[f"thigh.{s}"] = ((0.09 * x, 0, 0.9), (0.095 * x, 0, 0.5))
    J[f"shin.{s}"] = ((0.095 * x, 0, 0.5), (0.1 * x, 0.01, 0.11))
    J[f"foot.{s}"] = ((0.1 * x, 0.01, 0.11), (0.1 * x, -0.11, 0.03))
PARENT = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck"}
for s in "LR":
    PARENT.update({f"upper_arm.{s}": "chest", f"forearm.{s}": f"upper_arm.{s}", f"hand.{s}": f"forearm.{s}",
                   f"thigh.{s}": "hips", f"shin.{s}": f"thigh.{s}", f"foot.{s}": f"shin.{s}"})

def along(a, b):
    """Rotation matrix taking +Z to the direction a->b."""
    d = (Vector(b) - Vector(a)).normalized()
    return Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()

b = Builder("NPC_Mika")
# head + face, hair, cat ears
b.sphere((0, 0, 1.6), 0.105, M["face"], segs=10, rings=7, scale=(0.95, 1.0, 1.12), group="head")
b.sphere((0, 0.012, 1.625), 0.118, M["hair"], segs=10, rings=7, scale=(1.0, 1.05, 1.08), group="head", cut_below=1.66)
b.box((0, 0.065, 1.53), (0.235, 0.07, 0.22), M["hair"], uvmode="fit", group="head")          # back hair
b.box((0, -0.098, 1.69), (0.21, 0.035, 0.06), M["hair"], uvmode="fit", group="head")         # bangs
for x in (-1, 1):
    b.box((0.108 * x, -0.025, 1.535), (0.035, 0.09, 0.2), M["hair"], uvmode="fit", group="head")  # side locks
    b.cyl((0.065 * x, 0.0, 1.715), 0.04, 0.075, M["ears"], segs=3, r_top=0.004, group="head")
b.box((0.075, -0.1, 1.655), (0.04, 0.012, 0.015), make_mat("HairClip", None, mint, emit=0.6), group="head")
# neck, torso
b.cyl((0, 0, 1.41), 0.04, 0.12, M["skin"], segs=6, group="neck")
b.cyl((0, 0, 1.0), 0.12, 0.14, M["top"], segs=8, r_top=0.115, scale_xy=(1, 0.72), group="hips")
b.cyl((0, 0, 1.12), 0.15, 0.31, M["jacket"], segs=8, r_top=0.17, scale_xy=(1, 0.72), group="chest")
b.cyl((0, 0.0, 1.41), 0.13, 0.05, M["sleeve"], segs=8, r_top=0.09, scale_xy=(1, 0.8), group="chest")   # collar
b.box((0, 0.15, 1.25), (0.2, 0.1, 0.22), M["bag"], uvmode="fit", group="chest")              # backpack
for x in (-0.07, 0.07):
    b.box((x, 0.0, 1.33), (0.025, 0.25, 0.02), M["bag"], group="chest")                          # straps over shoulders
# skirt
b.cyl((0, 0, 0.72), 0.24, 0.29, M["skirt"], segs=10, r_top=0.14, scale_xy=(1, 0.85), group="hips")
# limbs
for s, x in (("L", 1), ("R", -1)):
    a0, a1 = J[f"upper_arm.{s}"]; f0, f1 = J[f"forearm.{s}"]; h0, h1 = J[f"hand.{s}"]
    b.cyl(a1, 0.058, (Vector(a0) - Vector(a1)).length + 0.04, M["sleeve"], segs=6, r_top=0.062,
          rot=along(a1, a0), group=f"upper_arm.{s}")
    b.cyl(f1, 0.052, (Vector(f0) - Vector(f1)).length, M["sleeve"], segs=6, r_top=0.056,
          rot=along(f1, f0), group=f"forearm.{s}")
    b.box(Vector(h0).lerp(Vector(h1), 0.5), (0.045, 0.07, 0.09), M["skin"], uvmode="fit", group=f"hand.{s}")
    t0, t1 = J[f"thigh.{s}"]; s0, s1 = J[f"shin.{s}"]
    b.cyl(t1, 0.058, 0.2, M["socks"], segs=6, r_top=0.062, group=f"thigh.{s}")
    b.cyl((t1[0], t1[1], t1[2] + 0.2), 0.064, 0.22, M["skin"], segs=6, r_top=0.072, group=f"thigh.{s}")
    b.cyl(s1, 0.045, (Vector(s0) - Vector(s1)).length + 0.02, M["socks"], segs=6, r_top=0.056,
          rot=along(s1, s0), group=f"shin.{s}")
    b.box((0.1 * x, -0.035, 0.075), (0.11, 0.22, 0.1), M["shoes"], uvmode="fit", group=f"foot.{s}")
    b.box((0.1 * x, -0.035, 0.0175), (0.12, 0.235, 0.035), M["shoes"], uvmode="fit", group=f"foot.{s}")

body = b.finish()

# --- armature ----------------------------------------------------------------
arm_data = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("NPC_Mika_Rig", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
eb = {}
for name, (h, t) in J.items():
    bone = arm_data.edit_bones.new(name)
    bone.head, bone.tail = h, t
    bone.roll = 0
    eb[name] = bone
for c, p in PARENT.items():
    eb[c].parent = eb[p]
    eb[c].use_connect = (Vector(eb[c].head) - Vector(eb[p].tail)).length < 1e-4
bpy.ops.object.mode_set(mode='OBJECT')
body.parent = rig
mod = body.modifiers.new("Armature", 'ARMATURE'); mod.object = rig

# --- idle animation: breathing, weight shift, head look, arm sway ------------
act = bpy.data.actions.new("Idle")
rig.animation_data_create(); rig.animation_data.action = act
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
L = 72  # frames at 24 fps = 3 s loop
def key(bone, f, rot=None, loc=None):
    pb = rig.pose.bones[bone]
    if rot is not None:
        pb.rotation_euler = [math.radians(r) for r in rot]; pb.keyframe_insert("rotation_euler", frame=f)
    if loc is not None:
        pb.location = loc; pb.keyframe_insert("location", frame=f)
for f in range(0, L + 1, 12):
    t = f / L * 2 * math.pi
    key("chest", f, rot=(1.5 * math.sin(t * 2), 0, 0))
    key("hips", f, rot=(0, 2.5 * math.sin(t), 0), loc=(0, 0.01 * math.sin(t), 0))
    key("head", f, rot=(3 * math.sin(t + 1), 0, 8 * math.sin(t)))
    for s, x in (("L", 1), ("R", -1)):
        key(f"upper_arm.{s}", f, rot=(2 * math.sin(t * 2 + (0 if s == "L" else 1)), 0, 0))
        key(f"thigh.{s}", f, rot=(0, 0, 0))
scene = bpy.context.scene
scene.render.fps = 24; scene.frame_start = 0; scene.frame_end = L
for fc in getattr(act, "fcurves", []):
    for kp in fc.keyframe_points: kp.interpolation = 'SINE'

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "npc_mika.blend"))
export_glb(os.path.join(OUT, "characters", "npc_mika.glb"), animations=True)
print("tris:", sum(len(p.vertices) - 2 for p in body.data.polygons), "verts:", len(body.data.vertices),
      "unassigned:", sum(1 for v in body.data.vertices if not v.groups))
