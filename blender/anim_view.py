# render a strip of frames of one animation from an exported character GLB (side + front views)
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; out, glb, anim = a[0], a[1], a[2]; frames = [int(x) for x in a[3].split(",")]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=glb)
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
act = [x for x in bpy.data.actions if x.name.startswith(anim)]
rig.animation_data_create()
for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
rig.animation_data.action = act[0]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.4, .38, .35, 1)
l = bpy.data.lights.new("k", 'SUN'); l.energy = 3; lo = bpy.data.objects.new("k", l); lo.rotation_euler = (.8, .2, .6); sc.collection.objects.link(lo)
c = bpy.data.cameras.new("c"); c.type = 'ORTHO'; c.ortho_scale = 2.2; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
sc.render.resolution_x = 330; sc.render.resolution_y = 440
import os
paths = []
for view, loc in (("side", (3.5, 0, 1.0)), ("front", (0, -3.5, 1.0))):
    co.location = loc; co.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    for f in frames:
        sc.frame_set(f); sc.render.filepath = os.path.join(out, f"av_{view}_{f}.png"); bpy.ops.render.render(write_still=True); paths.append(sc.render.filepath)
print("FRAMES", act[0].name, act[0].frame_range[:])
