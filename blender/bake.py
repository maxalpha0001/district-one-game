# Bakes lighting: UV2 lightmap atlases for big static surfaces (g=LM), per-vertex irradiance for props (g=VC/DOOR),
# then exports scene GLBs.  Usage: blender -b district.blend --python bake.py -- [samples]
import bpy, sys, os, math, json, bmesh
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "public", "scene"); os.makedirs(OUT, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SPP = int(args[0]) if args else 256
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
sc.cycles.samples = SPP; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        o.visible_camera = False
        o.data.color = tuple(c for c in o.data.color)

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

def apply_rot(objs):
    select(objs); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# ---------------------------------------------------------------- 1. lightmapped surfaces, one atlas per zone
LMS = {}
for zone, res in (("in", 4096), ("out", 2048)):
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.get("g") == "LM" and o.get("zone") == zone]
    for o in objs:
        if o.data.users > 1: o.data = o.data.copy()
    select(objs); bpy.ops.object.convert(target='MESH'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = bpy.context.view_layer.objects.active; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = f"LM_{zone}"; o["g"] = "LM"; o["zone"] = zone
    me = o.data; uv = me.uv_layers.new(name="lm"); me.uv_layers.active = uv
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin_method='FRACTION', margin=0.0016 if zone == "in" else 0.003, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    im = bpy.data.images.new(f"lm_{zone}", res, res, float_buffer=True); LMS[zone] = (o, im)

def set_bake_target(o, im):
    for m in o.data.materials:
        nt = m.node_tree; n = nt.nodes.get("BAKE") or nt.nodes.new("ShaderNodeTexImage"); n.name = "BAKE"; n.image = im
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n
for zone, (o, im) in LMS.items():
    for m in o.data.materials:
        if m.users > 1 and any(p for p in bpy.data.objects if p is not o and p.type == 'MESH' and m.name in p.data.materials): pass
    set_bake_target(o, im); o.data.uv_layers.active = o.data.uv_layers["lm"]
    select([o]); print("baking", zone, flush=True)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='IMAGE_TEXTURES', margin=6, use_clear=True)
    im.filepath_raw = os.path.join(HERE, f"lm_{zone}.exr"); im.file_format = 'OPEN_EXR'; im.save()
    o.data.uv_layers.active = o.data.uv_layers["UVMap"]; o.data.uv_layers["UVMap"].active_render = True
    for m in o.data.materials: m.node_tree.nodes.remove(m.node_tree.nodes["BAKE"])

# ---------------------------------------------------------------- 2. per-vertex irradiance for props
vc = [o for o in bpy.data.objects if o.type == 'MESH' and o.get("g") in ("VC", "DOOR")]
for o in vc:
    if o.data.users > 1: o.data = o.data.copy()
    a = o.data.color_attributes.get("irr") or o.data.color_attributes.new("irr", 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = a
select(vc); print("baking props", len(vc), flush=True)
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS', margin=0)
json.dump(dict(spp=SPP), open(os.path.join(HERE, "bake_done.json"), "w"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "district_baked.blend"))
print("BAKE DONE", flush=True)
