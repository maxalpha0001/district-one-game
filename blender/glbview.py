import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for i, f in enumerate(a[1:]):
    bpy.ops.import_scene.gltf(filepath=f)
    for o in bpy.context.selected_objects:
        if o.parent is None: o.location.x += i * .9
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .33, .3, 1)
l = bpy.data.lights.new("k", 'AREA'); l.energy = 300; l.size = 2; lo = bpy.data.objects.new("k", l); lo.location = (2, -3, 3); lo.rotation_euler = (.8, 0, .6); sc.collection.objects.link(lo)
n = len(a) - 1; c = bpy.data.cameras.new("c"); c.lens = 40; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
cx = (n - 1) * .45; co.location = (cx, -3.2 - n * .35, 1.1); co.rotation_euler = (Vector((cx, 0, .85)) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = 500 + 350 * n; sc.render.resolution_y = 800; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
