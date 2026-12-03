import sys as _s, os as _o; _s.path.append(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "pylib"))
# Generic, non-identifiable people for the scene (built with MPFB / MakeHuman CC0 assets).
# Each character: posed armature (game_engine rig) + meshes, plain PBR materials, exported as its own GLB.
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "public", "people"); os.makedirs(OUT, exist_ok=True)
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.mpfb")
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
from bl_ext.blender_org.mpfb.services.locationservice import LocationService
EYEDIR = os.path.join(LocationService.get_user_data("eyes"), "materials")
EXPR = os.path.join(LocationService.get_mpfb_data("targets"), "expression", "units", "caucasian")

def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

def make(name, gender, skin, hair, clothes, age=.5, weight=.5, muscle=.5, height=.5, brow="eyebrow001", race=(.15, .65, .2), extra_targets=()):
    h = HumanService._create_default_human_info_dict(); p = h["phenotype"]
    p.update(gender=gender, age=age, weight=weight, muscle=muscle, height=height); p["race"] = {"asian": race[0], "caucasian": race[1], "african": race[2]}
    h.update(name=name, rig="game_engine", eyes="low-poly/low-poly.mhclo", eyebrows=f"{brow}/{brow}.mhclo", eyelashes="eyelashes02/eyelashes02.mhclo",
             hair=f"{hair}/{hair}.mhclo" if hair else "", clothes=[f"{c}/{c}.mhclo" for c in clothes], skin_mhmat=skin, skin_material_type="GAMEENGINE", eyes_material_type="MAKESKIN", teeth="teeth_base/teeth_base.mhclo")
    s = HumanService.get_default_deserialization_settings(); s["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(h, s); rig = body.parent
    return rig, body

FACE = (("mouthOpen", ["mouth-open"]), ("blink", ["eye-left-closure", "eye-right-closure"]), ("smile", ["mouth-corner-puller"]),
        ("pucker", ["mouth-pursing"]), ("wide", ["mouth-retraction"]), ("press", ["mouth-compression"]), ("browUp", ["eyebrows-left-up", "eyebrows-right-up"]),
        ("lookL", []), ("squint", ["eye-left-slit", "eye-right-slit"]))
def add_face_keys(body):
    """bake expression targets into shape keys that survive export"""
    for nm, files in FACE:
        for f in files: TargetService.load_target(body, os.path.join(EXPR, f + ".target.gz"), weight=0.0, name=f)
    keys = body.data.shape_keys.key_blocks; n = len(body.data.vertices); out = {}
    for nm, files in FACE:
        if not files: continue
        d = [Vector() for _ in range(n)]
        for f in files:
            k = keys[f]; r = k.relative_key
            for i in range(n): d[i] += k.data[i].co - r.data[i].co
        out[nm] = d
    base = [Vector() for _ in range(n)]
    return base, out

def finalize_mesh(o):
    """apply shape keys / modifiers except armature so the GLB is clean"""
    bpy.context.view_layer.objects.active = o
    if o.data.shape_keys:
        o.shape_key_add(name="__mix", from_mix=True)
        for k in list(o.data.shape_keys.key_blocks):
            if k.name != "__mix": o.shape_key_remove(k)
        o.shape_key_remove(o.data.shape_keys.key_blocks["__mix"])
    for m in list(o.modifiers):
        if m.type == 'MASK':
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception as e: print("mask fail", e); o.modifiers.remove(m)
        elif m.type != 'ARMATURE': o.modifiers.remove(m)

import numpy as np

_cls = {}
def classify(im):
    """'n' normal map, 'd' diffuse, None skip -- decided from the pixels"""
    if im.name in _cls: return _cls[im.name]
    fp = (im.filepath or im.name).lower()
    if any(x in fp for x in ("_ao", "rough", "spec", "bump", "disp", "transl", "_ssc")): _cls[im.name] = None; return None
    w, h = im.size
    if w * h == 0: _cls[im.name] = None; return None
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)[::97]
    m = px[:, :3].mean(0); r = "n" if (m[2] > .7 and abs(m[0] - .5) < .12 and abs(m[1] - .5) < .12) or "normal" in fp else "d"
    _cls[im.name] = r; return r
def beard_mask(body, eyes, W):
    """rasterise jaw / moustache faces of the body into a UV-space mask"""
    from PIL import Image, ImageDraw, ImageFilter
    co = [v.co for v in body.data.vertices]; uv = body.data.uv_layers.active.data
    top = max(c.z for c in co); head = [c for c in co if c.z > top - .25 and abs(c.x) < .03]
    N = min(head, key=lambda c: c.y)          # nose tip (character faces -y)
    def inb(p):
        dz = p.z - N.z; ax = abs(p.x - N.x)
        if p.y > N.y + .11 or ax > .075: return False
        if dz < -.125: return False
        if ax < .028 and -.062 < dz < -.032 and p.y < N.y + .045: return False   # lips
        lim = -.022 if ax < .03 else (-.022 + (ax - .03) * .5)
        return dz < lim
    m = Image.new("L", (W, W), 0); d = ImageDraw.Draw(m)
    for p in body.data.polygons:
        if all(inb(co[i]) for i in p.vertices):
            d.polygon([(uv[li].uv.x * W, (1 - uv[li].uv.y) * W) for li in p.loop_indices], fill=255)
    return np.array(m.filter(ImageFilter.GaussianBlur(W / 300))).astype(np.float32)[::-1] / 255
def bearded(im, mask):
    w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    rng = np.random.default_rng(3); n = rng.random((h, w)).astype(np.float32)
    k = (mask * (.6 + .4 * (n > .3))).reshape(h, w, 1) * .93
    px[..., :3] = px[..., :3] * (1 - k) + np.array([.02, .016, .014]) * k
    o = bpy.data.images.new(im.name + "_beard", w, h, alpha=True); o.pixels.foreach_set(px.ravel()); o.pack(); return o
def tinted(im, tint):
    key = f"{im.name}_t{tint[0]:.2f}{tint[1]:.2f}{tint[2]:.2f}"
    if key in bpy.data.images: return bpy.data.images[key]
    w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
    lin = np.where(px[:, :3] <= .04045, px[:, :3] / 12.92, ((px[:, :3] + .055) / 1.055) ** 2.4) * np.array(tint, np.float32)
    px[:, :3] = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 0), 1 / 2.4) - .055)
    n = bpy.data.images.new(key, w, h, alpha=True); n.pixels.foreach_set(px.ravel()); n.pack(); return n
def plain_materials(o, tint=None, hairtint=(.30, .26, .24), skintint=None, beard=None):
    for i, m in enumerate(o.data.materials):
        if m is None: continue
        found = []
        def walk(nt):
            for n in nt.nodes:
                if n.type == 'TEX_IMAGE' and n.image: found.append(n.image)
                if n.type == 'GROUP' and n.node_tree: walk(n.node_tree)
        walk(m.node_tree); d = nrm = None
        for im in found:
            c = classify(im)
            if c == "d" and d is None: d = im
            if c == "n" and nrm is None: nrm = im
        nm = bpy.data.materials.new(m.name + "_p"); nm.use_nodes = True; nt = nm.node_tree; b = nt.nodes["Principled BSDF"]
        n_ = o.name.lower(); isskin = n_.endswith(".body"); ishair = any(x in n_ for x in ("short0", "long0", "bob0", "ponytail", "braid", "beard", "moustache")); isfine = any(x in n_ for x in ("eyelash", "eyebrow"))
        iseye = "low-poly" in n_ or "high-poly" in n_; isteeth = "teeth" in n_
        b.inputs["Roughness"].default_value = .48 if isskin else .5 if ishair else .12 if iseye else .3 if isteeth else .82
        if iseye:
            d = bpy.data.images.load(os.path.join(EYEDIR, "brown_eye.png"), check_existing=True)
        if d is not None:
            src = d
            if tint and not (isskin or ishair or isfine or iseye or isteeth): src = tinted(d, tint)
            if ishair: src = tinted(d, hairtint)
            if isskin and skintint: src = tinted(d, skintint)
            if isskin and beard is not None: src = bearded(src, beard)
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = src; nt.links.new(t.outputs[0], b.inputs["Base Color"])
            if ishair or isfine:
                nt.links.new(t.outputs[1], b.inputs["Alpha"]); nm.blend_method = 'CLIP'; nm.alpha_threshold = .3
        else:
            b.inputs["Base Color"].default_value = (.8, .78, .74, 1) if isteeth else (.02, .015, .012, 1)
        if nrm is not None and not iseye:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = nrm; t.image.colorspace_settings.name = "Non-Color"; nn = nt.nodes.new("ShaderNodeNormalMap"); nn.inputs[0].default_value = .8
            nt.links.new(t.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs["Normal"])
        nm["kind"] = "skin" if isskin else "hair" if ishair else "fine" if isfine else "eye" if iseye else "cloth"
        o.data.materials[i] = nm

def pb(rig, n): return rig.pose.bones.get(n)
def aim(rig, bone, d, roll=0):
    """rotate pose bone so that it points along armature-space direction d"""
    bpy.context.view_layer.update(); b = pb(rig, bone)
    if b is None: return
    cur = (b.tail - b.head).normalized(); d = Vector(d).normalized()
    q = cur.rotation_difference(d)
    M = b.matrix.copy(); loc = M.to_translation(); R = q.to_matrix().to_4x4() @ Matrix(M.to_3x3()).to_4x4()
    if roll: R = Matrix.Rotation(roll, 4, d) @ R
    R.translation = loc; b.matrix = R; bpy.context.view_layer.update()

# MPFB humans face -y.  Directions below are in armature space (x = character's left is +x?)  -> verified by the head/arm names
def pose_stand(rig, arms="down", lean=0.0, look=(0, -1, 0)):
    for s, sx in (("l", 1), ("r", -1)):
        if arms == "down": aim(rig, f"upperarm_{s}", (sx * .12, .02, -1)); aim(rig, f"lowerarm_{s}", (sx * .05, -.25, -1)); aim(rig, f"hand_{s}", (sx * .02, -.15, -1))
        elif arms == "pockets": aim(rig, f"upperarm_{s}", (sx * .22, .14, -1)); aim(rig, f"lowerarm_{s}", (sx * .05, -.55, -.75)); aim(rig, f"hand_{s}", (0, -.3, -1))
        elif arms == "counter": aim(rig, f"upperarm_{s}", (sx * .25, -.35, -1)); aim(rig, f"lowerarm_{s}", (-sx * .15, -1, -.25)); aim(rig, f"hand_{s}", (-sx * .1, -1, -.35))
        elif arms == "phone" and s == "r": aim(rig, f"upperarm_{s}", (sx * .15, -.1, -1)); aim(rig, f"lowerarm_{s}", (-.3 * sx, -.6, .7)); aim(rig, f"hand_{s}", (-.2 * sx, -.6, .8))
        elif arms == "phone": aim(rig, f"upperarm_{s}", (sx * .12, .02, -1)); aim(rig, f"lowerarm_{s}", (sx * .05, -.3, -1))
        elif arms == "cup" and s == "r": aim(rig, f"upperarm_{s}", (sx * .12, .05, -1)); aim(rig, f"lowerarm_{s}", (-.15 * sx, -1, .15)); aim(rig, f"hand_{s}", (-.1 * sx, -1, .3))
        elif arms == "cup": aim(rig, f"upperarm_{s}", (sx * .12, .02, -1)); aim(rig, f"lowerarm_{s}", (sx * .05, -.25, -1))
    if lean: aim(rig, "spine_02", (0, -lean, 1)); aim(rig, "spine_03", (0, -lean * 1.2, 1))
    aim(rig, "head", (look[0], look[1] * .1 - .05, 1)) if False else None

def pose_sit(rig, seat_z, arms="table", knees=.5, cross=False):
    for s, sx in (("l", 1), ("r", -1)):
        aim(rig, f"thigh_{s}", (sx * .12, -1, -.06)); aim(rig, f"calf_{s}", (sx * .04, .12 if knees > .3 else -.3, -1)); aim(rig, f"foot_{s}", (0, -1, -.25))
        if arms == "table": aim(rig, f"upperarm_{s}", (sx * .18, -.55, -1)); aim(rig, f"lowerarm_{s}", (-sx * .30, -1, .05)); aim(rig, f"hand_{s}", (-sx * .25, -1, -.1))
        elif arms == "lap": aim(rig, f"upperarm_{s}", (sx * .12, -.2, -1)); aim(rig, f"lowerarm_{s}", (-sx * .25, -1, -.25)); aim(rig, f"hand_{s}", (-sx * .2, -1, -.4))
        elif arms == "talk" and s == "r": aim(rig, f"upperarm_{s}", (sx * .2, -.4, -1)); aim(rig, f"lowerarm_{s}", (-sx * .1, -1, .55)); aim(rig, f"hand_{s}", (-sx * .1, -.6, 1))
        elif arms == "talk": aim(rig, f"upperarm_{s}", (sx * .18, -.55, -1)); aim(rig, f"lowerarm_{s}", (-sx * .30, -1, .05))
    aim(rig, "spine_01", (0, -.12, 1)); aim(rig, "spine_02", (0, -.18, 1)); aim(rig, "spine_03", (0, -.12, 1))
    bpy.context.view_layer.update()
    # lower the whole character so the thighs rest on the seat
    pel = rig.matrix_world @ pb(rig, "thigh_l").head
    rig.location.z += (seat_z + .085) - pel.z

def export(rig, name, keys=None, anim=False):
    meshes = [c for c in rig.children if c.type == 'MESH']
    if keys:
        body = [o for o in meshes if o.name.endswith(".body")][0]; base, out = keys
        for nm, co in out.items():
            a = body.data.attributes.new("d_" + nm, 'FLOAT_VECTOR', 'POINT')
            for i, c in enumerate(co): a.data[i].vector = c - base[i]
    for o in meshes:
        bpy.context.view_layer.objects.active = o; finalize_mesh(o)
    if keys:
        body.shape_key_add(name="Basis")
        for nm in out:
            k = body.shape_key_add(name=nm); a = body.data.attributes["d_" + nm]
            for i, v in enumerate(body.data.vertices): k.data[i].co = v.co + a.data[i].vector
            body.data.attributes.remove(a)
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True)
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), use_selection=True, export_format='GLB', export_yup=True, export_apply=False,
                              export_skins=True, export_morph=bool(keys), export_morph_normal=False, export_animations=anim, export_animation_mode='NLA_TRACKS', export_rest_position_armature=anim, export_anim_single_armature=True, export_force_sampling=False, export_optimize_animation_size=True, export_image_format='WEBP', export_image_quality=82, export_draco_mesh_compression_enable=False)

PEOPLE = json.load(open(os.path.join(HERE, "people.json")))
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for P in PEOPLE:
    if only and P["id"] not in only: continue
    reset()
    rig, body = make(P["id"], P["g"], P["skin"], P.get("hair"), P["clothes"], P.get("age", .5), P.get("weight", .5), P.get("muscle", .5), P.get("height", .5), P.get("brow", "eyebrow001"), tuple(P.get("race", (.15, .65, .2))))
    keys = add_face_keys(body) if P.get("face") else None
    anim = bool(P.get("clips"))
    if anim:
        import mocap_retarget as MR
        acts = []
        for spec in P["clips"]:
            nm, clip, t0, t1 = spec[:4]; opt = spec[4] if len(spec) > 4 else {}
            a, spd = MR.retarget(rig, clip, t0, t1, nm, loop=opt.get("loop", True), inplace=opt.get("mode", "drift"), face_yaw=opt.get("yaw"), posture=opt.get("posture", P.get("posture", 0.0)), calm=opt.get("calm", P.get("calm", 1.0)), smooth=opt.get("smooth", P.get("smooth", 0)))
            print("CLIP", P["id"], nm, round(spd, 3), a.get("hand"), flush=True); acts.append(a)
        MR.push_nla(rig, acts)
    else:
        bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
        if P["pose"] == "sit": pose_sit(rig, P.get("seat", .45), P.get("arms", "table"))
        else: pose_stand(rig, P.get("arms", "down"), P.get("lean", 0))
        bpy.ops.object.mode_set(mode='OBJECT')
    # apply the pose as the new rest pose so idle motion in the browser is relative to it
    bm_ = None
    if P.get("beard"):
        eyes = [c for c in rig.children if "low-poly" in c.name][0]; W = 2048; bm_ = beard_mask(body, eyes, W)
    for o in [c for c in rig.children if c.type == 'MESH']:
        plain_materials(o, tuple(P["tint"]) if P.get("tint") else None, tuple(P.get("hairtint", (.16, .13, .12))), tuple(P["skintint"]) if P.get("skintint") else None, bm_ if o is body else None)
    export(rig, P["id"], keys, anim)
    print("EXPORTED", P["id"], flush=True)
