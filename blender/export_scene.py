# district_baked.blend -> public/scene/*.glb   (run after bake.py)
import bpy, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "public", "scene"); os.makedirs(OUT, exist_ok=True)
S_VC = 6.0   # vertex irradiance encoding:  stored = sqrt(E / S_VC)

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

# encode vertex irradiance into a byte-friendly range and make it the exported colour
for o in [o for o in bpy.data.objects if o.type == 'MESH' and "irr" in o.data.color_attributes]:
    a = o.data.color_attributes["irr"]; n = len(a.data); v = np.empty(n * 4, np.float32); a.data.foreach_get("color", v); v = v.reshape(-1, 4)
    v[:, :3] = np.sqrt(np.clip(v[:, :3] / S_VC, 0, 1)); v[:, 3] = 1; a.data.foreach_set("color", v.ravel())
    o.data.color_attributes.active_color = a
    for k in list(o.data.color_attributes):
        if k.name != "irr": o.data.color_attributes.remove(k)

def merge(objs, name):
    objs = [o for o in objs if o.type == 'MESH']
    if not objs: return None
    for o in objs:
        if o.data.users > 1: o.data = o.data.copy()
    select(objs); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; return o

# drop projected-photo faces that fall outside the photo
import bmesh
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('fac_')]:
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active
    bad = [f for f in bm.faces if any(not (0.004 < l[uv].uv.x < 0.996 and 0.004 < l[uv].uv.y < 0.996) for l in f.loops)]
    bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free()
groups = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    g, z = o.get("g", "ST"), o.get("zone", "in")
    if g in ("DOOR", "DOORGL"): groups.setdefault(o.name, []).append(o); continue
    if g == "EM" and o.name.startswith("fac_"): g = "FAC"
    groups.setdefault(f"{g}_{z}", []).append(o)
for k, objs in groups.items(): merge(objs, k)
# the door keeps its hinge origin; glass becomes its child
d, dg = bpy.data.objects.get("door"), bpy.data.objects.get("doorglass")
if d and dg: dg.parent = d; dg.matrix_parent_inverse = d.matrix_world.inverted()

# glTF needs the lightmap UV second and the colour layer kept; images are re-encoded later by gltf-transform
for o in bpy.data.objects:
    if o.type == 'MESH' and "lm" in o.data.uv_layers:
        o.data.uv_layers["UVMap"].active_render = True
for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "district_raw.glb"), export_format='GLB', export_yup=True, export_apply=True, export_texcoords=True, export_normals=True,
                          export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_image_format='AUTO', export_materials='EXPORT', export_extras=True)
json.dump(dict(S_VC=S_VC), open(os.path.join(OUT, "bake_meta.json"), "w"))
print("EXPORTED SCENE")
