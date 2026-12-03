import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=a[1])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.3, .28, .25, 1)
l = bpy.data.lights.new("k", 'AREA'); l.energy = 120; l.size = 1; lo = bpy.data.objects.new("k", l); lo.location = (1, -2, 2.4); lo.rotation_euler = (.7, 0, .4); sc.collection.objects.link(lo)
c = bpy.data.cameras.new("c"); c.lens = 85; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
z = float(a[2]); co.location = (.0, -1.3, z); co.rotation_euler = (Vector((0, 0, z - .05)) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = 600; sc.render.resolution_y = 600; sc.render.filepath = a[0]; bpy.ops.render.render(write_still=True)
