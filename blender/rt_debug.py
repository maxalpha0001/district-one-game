import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.mpfb")
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
h = HumanService._create_default_human_info_dict(); h.update(rig="game_engine")
s = HumanService.get_default_deserialization_settings(); s["subdiv_levels"] = 0
body = HumanService.deserialize_from_dict(h, s); rig = body.parent
import mocap_retarget as MR
MR.DEBUG = True
src = MR.import_bvh("69_01")
sc = bpy.context.scene
def d(ob, b): pb = ob.pose.bones[b]; m = ob.matrix_world @ pb.matrix; return (m.to_3x3() @ Vector((0, 1, 0))).normalized()
def rd(ob, b): m = ob.matrix_world @ ob.pose.bones[b].bone.matrix_local; return (m.to_3x3() @ Vector((0, 1, 0))).normalized()
print("SRC rest dirs", {b: tuple(round(x, 2) for x in rd(src, b)) for b in ("Hips", "LeftUpLeg", "LeftArm", "LeftForeArm", "Spine1", "Head")})
print("TGT rest dirs", {b: tuple(round(x, 2) for x in rd(rig, b)) for b in ("pelvis", "thigh_l", "upperarm_l", "lowerarm_l", "spine_03", "head")})
sc.frame_set(300)
print("SRC f300", {b: tuple(round(x, 2) for x in d(src, b)) for b in ("LeftUpLeg", "LeftArm", "LeftForeArm")}, "hipsT", tuple(round(x, 2) for x in (src.matrix_world @ src.pose.bones["Hips"].matrix).translation))
src2 = src
bpy.data.objects.remove(src)
a, sp = MR.retarget(rig, "69_01", 2.5, 2.6, "t", loop=False, inplace="walk")
rig.animation_data.action = a; sc.frame_set(0)
print("TGT f0", {b: tuple(round(x, 2) for x in d(rig, b)) for b in ("thigh_l", "upperarm_l", "lowerarm_l")})
src = MR.import_bvh("69_01"); sc.frame_set(300)
print("SRC f300 again", {b: tuple(round(x, 2) for x in d(src, b)) for b in ("LeftUpLeg", "LeftArm", "LeftForeArm", "Hips")})
