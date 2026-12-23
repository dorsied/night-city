"""Stance and the looping Idle: weight on one leg, right hand resting by the holster."""
import bpy, math
from mathutils import Matrix, Quaternion, Vector
TAU = 2 * math.pi


def rot(x=0, y=0, z=0):
    r = math.radians; return (Matrix.Rotation(r(z), 3, 'Z') @ Matrix.Rotation(r(y), 3, 'Y') @ Matrix.Rotation(r(x), 3, 'X'))


def local(rig, bone, m):
    """World-axis rotation expressed in the bone's rest frame."""
    b = rig.data.bones[bone].matrix_local.to_3x3(); return (b.inverted() @ m @ b).to_quaternion()


# world-axis degrees: x tips forward/back, y leans sideways, z turns
STANCE = {"hips": (0, -3, 7), "spine": (-2, 3, 0), "chest": (2, 2, -4), "neck": (4, 0, -3), "head": (3, 5, 8),
          "shoulder.L": (0, -2, 0), "shoulder.R": (0, -3, 0),
          "upper_arm.L": (6, 5, 0), "forearm.L": (-16, 4, 10), "hand.L": (-4, 8, 0), "fingers.L": (0, 22, 0), "fingertips.L": (0, 28, 0),
          "upper_arm.R": (12, -2, 0), "forearm.R": (-24, -18, -10), "hand.R": (-8, -8, 0), "fingers.R": (0, -26, 0), "fingertips.R": (0, -34, 0), "thumb.R": (0, -8, 0),
          "thigh.L": (-9, -9, 6), "shin.L": (13, 0, 0), "foot.L": (-3, 9, 6), "thigh.R": (1, 6, -6), "shin.R": (1, 0, 0), "foot.R": (-2, -3, -4)}


def pose(rig, t=0.0, amount=1.0):
    s = math.sin; b = 1.1 * s(t * 2); w = s(t)
    add = {"chest": (b, 0, .6 * w), "spine": (.5 * b, .8 * w, 0), "hips": (0, -.8 * w, .8 * w), "head": (-.8 * b + 1.2 * s(t + 1), 1.0 * w, 4 * s(t + .6)), "neck": (0, 0, 1.5 * s(t + .6)),
           "upper_arm.L": (1.2 * s(t + .8), .8 * b, 0), "upper_arm.R": (1.0 * s(t + 2), -.8 * b, 0), "forearm.L": (1.5 * s(t + .3), 0, 0), "fingers.R": (0, 5 * s(t * 2 + 1), 0),
           "thigh.R": (0, .8 * w, -.8 * w), "thigh.L": (0, .8 * w, -.8 * w), "foot.R": (0, 0, 0)}
    for pb in rig.pose.bones:
        a = STANCE.get(pb.name, (0, 0, 0)); d = add.get(pb.name, (0, 0, 0))
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = local(rig, pb.name, rot(*[(x * amount + y) for x, y in zip(a, d)]))


def ground(rig, meshes, target=0.0):
    """Drops the hips so the lower sole touches the floor."""
    pb = rig.pose.bones["hips"]; pb.location = (0, 0, 0); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); z = 9.0
    for o in meshes:
        e = o.evaluated_get(dg); m = e.to_mesh(); z = min(z, min(v.co.z for v in m.vertices)); e.to_mesh_clear()
    b = rig.data.bones["hips"].matrix_local.to_3x3(); pb.location = b.inverted() @ Vector((0, 0, target - z))


def idle(rig, soles, frames=96, step=12):
    act = bpy.data.actions.new("Idle"); act.use_fake_user = True; rig.animation_data_create(); rig.animation_data.action = act
    for f in range(0, frames + 1, step):
        pose(rig, f / frames * TAU); ground(rig, soles)
        for pb in rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["hips"].keyframe_insert("location", frame=f)
    s = bpy.context.scene; s.render.fps = 24; s.frame_start = 0; s.frame_end = frames; return act
