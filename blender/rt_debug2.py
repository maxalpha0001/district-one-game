import bpy, sys
from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
print("ACTIONS", [a.name for a in bpy.data.actions], "nla", [t.name for t in rig.animation_data.nla_tracks] if rig.animation_data else None, "act", rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None)
def d(b): pb = rig.pose.bones[b]; m = rig.matrix_world @ pb.matrix; return tuple(round(x, 2) for x in (m.to_3x3() @ Vector((0, 1, 0))).normalized())
a = [x for x in bpy.data.actions if x.name.startswith("walk")][0]
for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
rig.animation_data.action = a
for f in (0, 10, 30):
    bpy.context.scene.frame_set(f); print("F", f, "ua", d("upperarm_l"), "la", d("lowerarm_l"), "th", d("thigh_l"), "pel", d("pelvis"), "rot_mode", rig.pose.bones["upperarm_l"].rotation_mode)
print("fcurves", len(a.fcurves), [fc.data_path for fc in a.fcurves][:6])
