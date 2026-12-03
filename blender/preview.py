import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]; which = sys.argv[sys.argv.index("--") + 2:]
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.0
V = {"7924": ((.09, -2.80, 1.50), (-.06, 5, 1.32), 24), "7914": ((.0, 4.7, 1.38), (-.06, -3, 1.25), 24), "7938": ((-.85, 3.1, 1.72), (-.10, 5.6, 1.55), 24), "street": ((1.43, -14.7, .9), (-.2, -4, 1.6), 24), "porch": ((.2, -7.6, .9), (0, -3, 1.1), 22), "7926": ((.2, -1.0, 1.5), (1.6, -2.2, .8), 16), "7933": ((-.6, 1.15, 1.35), (-1.9, 3.4, .95), 18)}
for k in which:
    loc, t, f = V[k]; c = bpy.data.cameras.new(k); c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = f * 36 / 34.6; o = bpy.data.objects.new(k, c); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(t) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = (900, 675) if k == "7938" else (675, 900)
    if k == "7938": c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36
    sc.render.filepath = out + f"/r_{k}.png"; bpy.ops.render.render(write_still=True)
