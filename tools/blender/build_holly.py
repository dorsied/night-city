"""Holly: cosplayer from Kitaygorod, cowboy hat, plaid poncho, revolver, guitar.

blender --background --python tools/blender/build_holly.py [-- --turnaround]
Writes assets/models/source/holly.blend, assets/models/characters/holly.glb
(rigged, A-pose rest, `Idle` animation), holly_guitar.glb (prop) and, with
--turnaround, docs/renders/holly-turnaround.png.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Quaternion
from common import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
SRC = os.path.join(OUT, "source")
TURNAROUND = "--turnaround" in sys.argv

reset()
R = np.random.default_rng(11)

def tex(w, h, c, n=14):
    a = np.zeros((h, w, 3), float); a[:] = c
    a += ((R.random((h, w)) - 0.5) * n)[..., None]
    return a
def img(name, a): return to_image(name, np.clip(a, 0, 255).astype(np.uint8))

# --- palette (soft, sampled from the references) ------------------------------
SKIN = (240, 212, 196)
HAIR = (30, 27, 48); HAIR_HI = (62, 66, 110)
EYE = (110, 160, 80)
HAT = (112, 78, 58); BAND = (184, 146, 96)
SHIRT = (46, 110, 74)
PONCHO = (204, 158, 84); PLAID = (150, 100, 50)
FUR = (240, 234, 218)
PANTS = (62, 42, 34)
BOOT = (124, 78, 46)
LEATHER = (110, 70, 42)
STEEL = (150, 152, 158)

skin = tex(8, 8, SKIN, 6)
# face: u wraps 360 deg (front = u 0.5), v bottom->top of the head sphere
face = tex(64, 32, SKIN, 5)
for cx, d in ((27, -1), (36, 1)):          # half-lidded green eyes
    face[14:17, cx - 2:cx + 2] = EYE
    face[16, cx - 2:cx + 2] = mix(EYE, (40, 60, 30), 0.5)
    face[15, cx - 1 if d < 0 else cx] = (20, 30, 20)          # pupil
    face[13, cx - 3:cx + 3] = (25, 20, 35)                    # heavy upper lid
    face[14, cx - 2:cx + 2] = mix(EYE, (25, 20, 35), 0.5)
    face[11, cx - 3:cx + 2] = mix(HAIR, SKIN, 0.4)            # brow
face[18:20, 23:26] = mix(SKIN, (230, 140, 140), 0.3)
face[18:20, 38:41] = mix(SKIN, (230, 140, 140), 0.3)         # blush
face[19, 31:33] = mix(SKIN, (150, 110, 100), 0.35)            # nose shadow
face[22, 30:34] = (200, 120, 120)                             # lips
face[22, 33] = mix(SKIN, (200, 120, 120), 0.5)                # smirk
hair = tex(16, 16, HAIR, 8)
for x in range(1, 16, 4): hair[:, x] = mix(HAIR, HAIR_HI, 0.6)
hat = tex(16, 16, HAT, 10)
band = tex(8, 8, BAND, 8)
# shirt: wraps u (front = u 0.25), top rows = neckline
shirt = tex(32, 32, SHIRT, 10)
shirt[:9, 4:13] = SKIN                    # open collar / bare chest V
shirt[:5, 3:15] = SKIN
shirt[:, 8] = mix(SHIRT, (20, 50, 30), 0.4)
shirt[9:, 8] = mix(SHIRT, (20, 50, 30), 0.5)
# plaid poncho
poncho = tex(32, 32, PONCHO, 12)
for i in range(0, 32, 8):
    poncho[:, i] = mix(PONCHO, PLAID, 0.7); poncho[i, :] = mix(PONCHO, PLAID, 0.7)
    poncho[:, (i + 4) % 32] = mix(PONCHO, PLAID, 0.25); poncho[(i + 4) % 32, :] = mix(PONCHO, PLAID, 0.25)
poncho[-2:, :] = mix(PONCHO, PLAID, 0.5)  # hem
fur = tex(16, 16, FUR, 22)
pants = tex(16, 32, PANTS, 10)
pants[:, 7] = mix(PANTS, (20, 12, 10), 0.4)   # seam
boot = tex(16, 16, BOOT, 10); boot[-3:, :] = mix(BOOT, (40, 25, 15), 0.5)
leather = tex(8, 8, LEATHER, 10)
steel = tex(8, 8, STEEL, 16)

M = dict(skin=make_mat("Skin", img("tx_skin", skin)), face=make_mat("Face", img("tx_face", face)),
         hair=make_mat("Hair", img("tx_hair", hair)), hat=make_mat("Hat", img("tx_hat", hat)),
         band=make_mat("HatBand", img("tx_band", band)), shirt=make_mat("Shirt", img("tx_shirt", shirt)),
         poncho=make_mat("Poncho", img("tx_poncho", poncho)), fur=make_mat("Fur", img("tx_fur", fur)),
         pants=make_mat("Pants", img("tx_pants", pants)), boot=make_mat("Boots", img("tx_boots", boot)),
         leather=make_mat("Leather", img("tx_leather", leather)),
         steel=make_mat("Steel", img("tx_steel", steel), rough=0.4, metal=0.6))

# --- skeleton (Blender: Z up, faces -Y, her left = +X), A-pose ---------------
A = math.radians(45)
J = {
    "hips": ((0, 0, 0.96), (0, 0, 1.08)), "spine": ((0, 0, 1.08), (0, 0, 1.22)),
    "chest": ((0, 0, 1.22), (0, 0, 1.42)), "neck": ((0, 0, 1.42), (0, 0, 1.5)),
    "head": ((0, 0, 1.5), (0, 0, 1.76)),
}
for s, x in (("L", 1), ("R", -1)):
    sh = Vector((0.16 * x, 0, 1.39)); d = Vector((math.sin(A) * x, 0, -math.cos(A)))
    el = sh + d * 0.27; wr = el + d * 0.24 + Vector((0, -0.01, 0)); ht = wr + d * 0.09
    J[f"upper_arm.{s}"] = (tuple(sh), tuple(el))
    J[f"forearm.{s}"] = (tuple(el), tuple(wr))
    J[f"hand.{s}"] = (tuple(wr), tuple(ht))
    J[f"thigh.{s}"] = ((0.085 * x, 0, 0.95), (0.09 * x, 0, 0.53))
    J[f"shin.{s}"] = ((0.09 * x, 0, 0.53), (0.095 * x, 0.01, 0.11))
    J[f"foot.{s}"] = ((0.095 * x, 0.01, 0.11), (0.095 * x, -0.12, 0.03))
PARENT = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck"}
for s in "LR":
    PARENT.update({f"upper_arm.{s}": "chest", f"forearm.{s}": f"upper_arm.{s}", f"hand.{s}": f"forearm.{s}",
                   f"thigh.{s}": "hips", f"shin.{s}": f"thigh.{s}", f"foot.{s}": f"shin.{s}"})

def along(a, b):
    """Rotation matrix taking +Z to the direction a->b."""
    d = (Vector(b) - Vector(a)).normalized()
    return Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()

def cone(b, base, tip, r, mat, group, segs=3):
    """Pointed spike from base to tip (hair strands)."""
    return b.cyl(base, r, (Vector(tip) - Vector(base)).length, mat, segs=segs, r_top=0.002,
                 rot=along(base, tip), group=group)

def ring_skirt(b, z_top, r_top, z_bot_fn, r_bot, mat, segs, group, sy=0.8, uv_tile=None):
    """Open frustum whose hem height varies with angle (poncho, collar)."""
    bm = b.bm
    top, bot = [], []
    for i in range(segs):
        t = 2 * math.pi * i / segs
        c, s = math.cos(t), math.sin(t)
        top.append(bm.verts.new((r_top * c, r_top * s * sy, z_top)))
        bot.append(bm.verts.new((r_bot * c, r_bot * s * sy, z_bot_fn(t))))
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append(bm.faces.new((top[i], bot[i], bot[j], top[j])))
    bm.normal_update()
    mi = b.mat_index(mat)
    for k, f in enumerate(faces):
        f.material_index = mi
        for l in f.loops:
            v = l.vert
            i = (top.index(v) if v in top else bot.index(v))
            u = i / segs
            if k == segs - 1 and i == 0: u = 1.0
            l[b.uv].uv = (u * (uv_tile or 1), (v.co.z - 0.85) * 2)
            b.vgroup_of_vert[v] = group
    return faces

def hat_brim(b, center, ri, ro, segs, mat, group):
    """Wide brim, sides curled up, built as a thin closed ring."""
    bm = b.bm
    cx, cy, cz = center
    ti, to, bi, bo = [], [], [], []
    for i in range(segs):
        t = 2 * math.pi * i / segs
        c, s = math.cos(t), math.sin(t)
        lift = 0.055 * abs(c) ** 3 - 0.012 * abs(s)
        ti.append(bm.verts.new((cx + ri * c, cy + ri * s * 0.92, cz)))
        to.append(bm.verts.new((cx + ro * c * 1.05, cy + ro * s * 0.92, cz + lift)))
        bi.append(bm.verts.new((cx + ri * c, cy + ri * s * 0.92, cz - 0.012)))
        bo.append(bm.verts.new((cx + ro * c * 1.05, cy + ro * s * 0.92, cz + lift - 0.01)))
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append(bm.faces.new((ti[i], to[i], to[j], ti[j])))
        faces.append(bm.faces.new((bi[j], bo[j], bo[i], bi[i])))
        faces.append(bm.faces.new((to[i], bo[i], bo[j], to[j])))
    bm.normal_update()
    b._finish_faces(faces, mat, "world", 0.25, group)
    return faces

b = Builder("Holly")
HC = Vector((0, 0, 1.6))
# head + face
b.sphere(HC, 0.1, M["face"], segs=10, rings=7, scale=(0.93, 1.0, 1.12), group="head")
# hair: cap + messy spikes (bangs, side locks, nape)
b.sphere(HC + Vector((0, 0.012, 0.02)), 0.112, M["hair"], segs=10, rings=6, scale=(1.0, 1.05, 1.05),
         group="head", cut_below=1.625)
for x, ztip, ytip in ((-0.06, 1.6, -0.1), (-0.02, 1.585, -0.108), (0.025, 1.59, -0.107), (0.065, 1.605, -0.095)):
    cone(b, (x * 0.9, -0.085, 1.685), (x * 1.15, ytip, ztip), 0.03, M["hair"], "head")
for x in (-1, 1):
    cone(b, (0.085 * x, -0.04, 1.65), (0.112 * x, -0.055, 1.525), 0.032, M["hair"], "head")
    cone(b, (0.095 * x, 0.02, 1.65), (0.13 * x, 0.01, 1.54), 0.035, M["hair"], "head")
    cone(b, (0.07 * x, 0.075, 1.64), (0.1 * x, 0.1, 1.52), 0.035, M["hair"], "head")
cone(b, (0, 0.09, 1.64), (0, 0.12, 1.51), 0.04, M["hair"], "head")
# cowboy hat (tilted, as a group)
n_before = len(b.bm.verts)
HB = Vector((0, 0.005, 1.675))
b.cyl(HB, 0.108, 0.105, M["hat"], segs=8, r_top=0.088, scale_xy=(1.05, 0.95), group="head")
b.cyl(HB + Vector((0, 0, 0.004)), 0.112, 0.03, M["band"], segs=8, r_top=0.109, scale_xy=(1.05, 0.95),
      group="head", cap=False)
hat_brim(b, HB, 0.1, 0.215, 12, M["hat"], "head")
b.bm.verts.ensure_lookup_table()
hat_verts = b.bm.verts[n_before:]
tilt = Matrix.Translation(HB) @ Matrix.Rotation(math.radians(-7), 4, 'X') @ Matrix.Rotation(math.radians(6), 4, 'Y') @ Matrix.Translation(-HB)
bmesh.ops.transform(b.bm, matrix=tilt, verts=list(hat_verts))
# crown dent: pull the front-top verts down a little
for v in hat_verts:
    if v.co.z > 1.77: v.co.z -= 0.015 * max(0.0, -v.co.y / 0.09)
# neck, torso (green shirt open at the collar), hips
b.cyl((0, 0, 1.41), 0.038, 0.12, M["skin"], segs=6, group="neck")
b.cyl((0, 0, 1.06), 0.115, 0.16, M["shirt"], segs=8, r_top=0.13, scale_xy=(1, 0.72), group="spine")
b.cyl((0, 0, 1.2), 0.13, 0.23, M["shirt"], segs=8, r_top=0.15, scale_xy=(1, 0.72), group="chest")
for x in (-1, 1):   # collar points
    b.box((0.045 * x, -0.094, 1.45), (0.045, 0.015, 0.04), M["shirt"], uvmode="world", rot_z=0.3 * x, group="chest")
b.cyl((0, 0, 0.9), 0.125, 0.16, M["pants"], segs=8, r_top=0.118, scale_xy=(1, 0.75), group="hips")
# poncho: plaid, flared, pointed front/back hem, fur collar
ponch = ring_skirt(b, 1.42, 0.2, lambda t: 1.0 - 0.1 * abs(math.sin(t - 0.3)) ** 1.5 - 0.03 * (math.sin(t) < 0),
                   0.34, M["poncho"], 12, "chest", sy=0.72, uv_tile=3)
b.cyl((0, 0, 1.39), 0.25, 0.075, M["fur"], segs=10, r_top=0.095, scale_xy=(1, 0.78), group="chest", cap=False)
b.cyl((0, 0, 1.375), 0.255, 0.03, M["fur"], segs=10, r_top=0.25, scale_xy=(1, 0.78), group="chest", cap=False)
# gun belt + holster with revolver on her right hip
b.cyl((0, 0, 0.98), 0.125, 0.04, M["leather"], segs=8, r_top=0.123, scale_xy=(1.02, 0.77), group="hips", cap=False)
b.box((-0.135, -0.01, 0.9), (0.04, 0.075, 0.16), M["leather"], uvmode="fit", group="hips")
b.box((-0.135, -0.03, 0.99), (0.028, 0.03, 0.07), M["leather"], uvmode="fit", group="hips")   # grip
b.box((-0.135, 0.005, 0.975), (0.036, 0.045, 0.035), M["steel"], uvmode="fit", group="hips")   # cylinder/hammer
b.box((-0.12, -0.01, 0.82), (0.012, 0.03, 0.06), M["leather"], group="thigh.R")                 # leg strap tie
b.cyl((-0.09, 0, 0.8), 0.073, 0.025, M["leather"], segs=6, r_top=0.073, group="thigh.R", cap=False)
# limbs
for s, x in (("L", 1), ("R", -1)):
    a0, a1 = J[f"upper_arm.{s}"]; f0, f1 = J[f"forearm.{s}"]; h0, h1 = J[f"hand.{s}"]
    mid = Vector(a0).lerp(Vector(a1), 0.45)
    b.cyl(mid, 0.05, (Vector(a0) - mid).length, M["shirt"], segs=6, r_top=0.055,   # short sleeve
          rot=along(mid, a0), group=f"upper_arm.{s}")
    b.cyl(a1, 0.036, (mid - Vector(a1)).length + 0.01, M["skin"], segs=6, r_top=0.04,
          rot=along(a1, mid), group=f"upper_arm.{s}")
    b.cyl(f1, 0.028, (Vector(f0) - Vector(f1)).length, M["skin"], segs=6, r_top=0.036,
          rot=along(f1, f0), group=f"forearm.{s}")
    hc = Vector(h0).lerp(Vector(h1), 0.5)
    b.box(hc, (0.03, 0.065, 0.09), M["skin"], uvmode="fit", group=f"hand.{s}",)
    t0, t1 = J[f"thigh.{s}"]; s0, s1 = J[f"shin.{s}"]
    b.cyl(t1, 0.058, (Vector(t0) - Vector(t1)).length + 0.03, M["pants"], segs=6, r_top=0.075,
          rot=along(t1, t0), group=f"thigh.{s}")
    b.cyl((s1[0], s1[1], 0.06), 0.078, (Vector(s0) - Vector(s1)).length + 0.05, M["pants"], segs=6,
          r_top=0.054, group=f"shin.{s}", cap=False)        # bootcut flare over the boot
    # cowboy boot: shaft, foot, heel, pointed toe
    b.cyl((s1[0], s1[1], 0.03), 0.05, 0.13, M["boot"], segs=6, r_top=0.048, group=f"shin.{s}")
    b.box((0.095 * x, -0.04, 0.05), (0.085, 0.17, 0.07), M["boot"], uvmode="fit", group=f"foot.{s}")
    b.box((0.095 * x, 0.03, 0.02), (0.07, 0.06, 0.04), M["leather"], uvmode="fit", group=f"foot.{s}")
    cone(b, (0.095 * x, -0.11, 0.045), (0.095 * x, -0.17, 0.03), 0.04, M["boot"], f"foot.{s}", segs=4)

body = b.finish()

# --- armature ----------------------------------------------------------------
arm_data = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("Holly_Rig", arm_data)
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

# --- idle: arms relaxed down from the A-pose, breathing, weight shift --------
act = bpy.data.actions.new("Idle"); act.use_fake_user = True
rig.animation_data_create(); rig.animation_data.action = act
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'

def local_rot(bone, world_q):
    """World-space rotation -> pose-bone local quaternion (rest frame)."""
    m = rig.data.bones[bone].matrix_local.to_3x3()
    return (m.inverted() @ world_q.to_matrix() @ m).to_quaternion()

L = 72  # frames at 24 fps = 3 s loop
def key(bone, f, q=None, loc=None):
    pb = rig.pose.bones[bone]
    if q is not None:
        pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
    if loc is not None:
        pb.location = loc; pb.keyframe_insert("location", frame=f)
def e(x=0, y=0, z=0):
    return Matrix.Rotation(math.radians(z), 3, 'Z').to_quaternion() @ \
        Matrix.Rotation(math.radians(y), 3, 'Y').to_quaternion() @ Matrix.Rotation(math.radians(x), 3, 'X').to_quaternion()
for f in range(0, L + 1, 12):
    t = f / L * 2 * math.pi
    key("chest", f, q=local_rot("chest", e(x=1.5 * math.sin(t * 2))))
    key("hips", f, q=local_rot("hips", e(y=2.5 * math.sin(t))), loc=(0, 0.01 * math.sin(t), 0))
    key("head", f, q=local_rot("head", e(x=3 * math.sin(t + 1), z=6 * math.sin(t))))
    for s, x in (("L", 1), ("R", -1)):
        sw = 2 * math.sin(t * 2 + (0 if s == "L" else 1))
        key(f"upper_arm.{s}", f, q=local_rot(f"upper_arm.{s}", e(x=sw, y=34 * x)))
        key(f"forearm.{s}", f, q=local_rot(f"forearm.{s}", e(x=-6)))
scene = bpy.context.scene
scene.render.fps = 24; scene.frame_start = 0; scene.frame_end = L
for fc in getattr(act, "fcurves", []):
    for kp in fc.keyframe_points: kp.interpolation = 'SINE'
rig.animation_data.action = None   # keep the rest A-pose in the .blend view

# --- guitar prop (separate object) -------------------------------------------
def slab(gb, outline, y0, y1, mat):
    """Extrude an XZ outline (list of (x,z)) between y0 and y1."""
    bm = gb.bm
    front = [bm.verts.new((x, y0, z)) for x, z in outline]
    back = [bm.verts.new((x, y1, z)) for x, z in outline]
    faces = [bm.faces.new(front[::-1]), bm.faces.new(back)]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((front[i], front[j], back[j], back[i])))
    bm.normal_update()
    gb._finish_faces(faces, mat, "fit", 1, "guitar")
    return faces

GBODY = (184, 108, 52)
gtex = tex(16, 16, GBODY, 14)
for y in range(0, 16, 3): gtex[y, :] = mix(GBODY, (130, 70, 30), 0.4)   # wood grain
gmat = make_mat("GuitarBody", img("tx_guitar_body", gtex))
pg = tex(16, 16, (236, 230, 214), 6)
for r in (4, 8, 12): pg[r, 5:11] = (60, 45, 40)                         # pickups
pgmat = make_mat("Pickguard", img("tx_pickguard", pg))
neck = tex(8, 32, (196, 150, 90), 8); neck[:, 3:5] = (90, 60, 40)
nmat = make_mat("GuitarNeck", img("tx_guitar_neck", neck))
gb = Builder("Holly_Guitar")
body_outline = [(0.0, 0.0), (0.13, 0.03), (0.17, 0.12), (0.12, 0.22), (0.15, 0.36), (0.1, 0.33),
                (0.05, 0.27), (-0.05, 0.27), (-0.1, 0.38), (-0.14, 0.33), (-0.12, 0.22),
                (-0.17, 0.12), (-0.13, 0.03)]
slab(gb, body_outline, -0.022, 0.022, gmat)
slab(gb, [(-0.07, 0.05), (0.06, 0.04), (0.11, 0.14), (0.06, 0.25), (-0.06, 0.25), (-0.11, 0.16)],
     -0.026, -0.022, pgmat)
slab(gb, [(-0.022, 0.24), (0.022, 0.24), (0.02, 0.86), (-0.02, 0.86)], -0.018, 0.012, nmat)
slab(gb, [(-0.022, 0.86), (0.03, 0.86), (0.045, 1.0), (0.01, 1.0)], -0.012, 0.008, nmat)
guitar = gb.finish()
guitar.data.name = "Holly_Guitar"

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "holly.blend"))

def export_sel(objs, path, animations):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_animations=animations,
                              export_image_format='AUTO', export_yup=True)

rig.animation_data.action = act
export_sel([rig, body], os.path.join(OUT, "characters", "holly.glb"), True)
rig.animation_data.action = None
export_sel([guitar], os.path.join(OUT, "characters", "holly_guitar.glb"), False)
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print("HOLLY tris:", tris(body), "verts:", len(body.data.vertices), "guitar tris:", tris(guitar),
      "materials:", len(body.data.materials),
      "unassigned:", sum(1 for v in body.data.vertices if not v.groups))

# --- optional turnaround render ----------------------------------------------
if TURNAROUND:
    guitar.location = (0.5, -0.05, 0.0); guitar.rotation_euler = (0, math.radians(-14), 0)
    W, H = 480, 720
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: sc.render.engine = eng; break
        except TypeError: pass
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W"); sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.84, 0.6, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
    sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.0
    sc.collection.objects.link(cam); sc.camera = cam
    target = Vector((0, 0, 0.92))
    tiles = []
    tmp = os.path.join(bpy.app.tempdir, "holly_view.png")
    for ang in (0, 45, 90, 180):          # front, 3/4, side, back
        a = math.radians(ang)
        d = Vector((-math.sin(a), -math.cos(a), 0))
        cam.location = target + d * 5
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)
        tiles.append(px.copy()); bpy.data.images.remove(im)
    sheet = np.concatenate(tiles, axis=1)
    out = bpy.data.images.new("turnaround", W * 4, H, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    os.makedirs(os.path.join(ROOT, "docs", "renders"), exist_ok=True)
    out.filepath_raw = os.path.join(ROOT, "docs", "renders", "holly-turnaround.png")
    out.file_format = 'PNG'; out.save()
    print("HOLLY turnaround written")
