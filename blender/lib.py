import bpy, bmesh, math, os, random, json
from mathutils import Vector, Matrix, Euler, noise as mnoise
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = HERE + "/tex/"
MATS = {}; COL = []     # COL: collision shapes
R = random.Random(5)

def img(n, data=False):
    i = bpy.data.images.get(n) or bpy.data.images.load(TEX + n)
    i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i

def mat(name, color=(.8, .8, .8), rough=.6, metal=0, tex=None, nrm=None, rtex=None, uv=1.0, emit=None, estr=0, etex=None, alpha=None, nstr=1.0, tint=None, clip=False):
    """uv = metres covered by one texture repeat (used by boxuv)"""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    def tn(n, data=False):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(n, data); return t
    if tex:
        t = tn(tex)
        if tint:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            nt.links.new(t.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        else: nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if clip:
            nt.links.new(t.outputs[1], b.inputs["Alpha"]); m.blend_method = "CLIP"; m.alpha_threshold = .4; m["clip"] = 1
    if nrm:
        t = tn(nrm, True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = nstr
        nt.links.new(t.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if rtex:
        t = tn(rtex, True); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"])
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if etex:
        t = tn(etex); nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = estr; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Specular IOR Level"].default_value = 0
    if alpha is not None: b.inputs["Alpha"].default_value = alpha; m.blend_method = "BLEND"
    m["uv"] = uv; MATS[name] = m; return m

def obj(name, bm, m, g="LM", zone="in", smooth=False, uvs=None, loc=None, rot=None, keepuv=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    ml = m if isinstance(m, list) else [m]
    for x in ml: me.materials.append(x)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if loc: o.location = loc
    if rot: o.rotation_euler = rot
    o["g"] = g; o["zone"] = zone
    if not keepuv: boxuv(o)
    return o

def boxuv(o, rotate=False):
    me = o.data; uv = (me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")).data
    off = (R.random() * 3, R.random() * 3) if o.get("g") == "VC" else (0, 0)
    for p in me.polygons:
        s = 1 / (me.materials[p.material_index]["uv"] if me.materials else 1); n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a]
            uv[li].uv = (u * s + off[0], v * s + off[1])

def box(name, x0, x1, y0, y1, z0, z1, m, g="LM", zone="in", bevel=0, seg=2, col=False, **k):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect='EDGES', profile=.5)
    if col: COL.append(["box", x0, x1, y0, y1])
    o = obj(name, bm, m, g, zone, smooth=bool(bevel), **k)
    if bevel: shade_auto(o)
    return o

def shade_auto(o, ang=40):
    me = o.data
    for p in me.polygons: p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang): e.smooth = False
    bm.to_mesh(me); bm.free()

def quad(name, pts, m, g="LM", zone="in", uv=((0, 0), (1, 0), (1, 1), (0, 1)), **k):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs); l = bm.loops.layers.uv.new("UVMap")
    if uv:
        for lp, c in zip(f.loops, uv): lp[l].uv = c
    return obj(name, bm, m, g, zone, keepuv=bool(uv), **k)

def addbox(bm, c, s, rot=None, mi=0, taper=1.0):
    """append a box to a bmesh. c centre, s size; taper scales the bottom"""
    M = Matrix.Translation(c) @ (Euler(rot).to_matrix().to_4x4() if rot else Matrix())
    vs = []
    for dz in (-.5, .5):
        k = taper if dz < 0 else 1
        for dx, dy in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): vs.append(bm.verts.new(M @ Vector((dx * s[0] * k, dy * s[1] * k, dz * s[2]))))
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fc = bm.faces.new([vs[i] for i in f]); fc.material_index = mi

def addrod(bm, a, b, r, seg=8, mi=0, r2=None, cap=True):
    a, b = Vector(a), Vector(b); d = (b - a); q = d.to_track_quat('Z', 'Y').to_matrix(); r2 = r if r2 is None else r2
    ra = [bm.verts.new(a + q @ Vector((math.cos(t) * r, math.sin(t) * r, 0))) for t in [2 * math.pi * i / seg for i in range(seg)]]
    rb = [bm.verts.new(b + q @ Vector((math.cos(t) * r2, math.sin(t) * r2, 0))) for t in [2 * math.pi * i / seg for i in range(seg)]]
    for i in range(seg):
        f = bm.faces.new((ra[i], ra[(i + 1) % seg], rb[(i + 1) % seg], rb[i])); f.material_index = mi; f.smooth = True
    if cap:
        for f in (bm.faces.new(ra[::-1]), bm.faces.new(rb)): f.material_index = mi

def addtube(bm, pts, r, seg=8, mi=0, closed=False, flat=None):
    """sweep circle (or flat=(w,h) rect) along pts"""
    pts = [Vector(p) for p in pts]; n = len(pts); rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[i - 1]) if closed or 0 < i < n - 1 else (pts[1] - pts[0] if i == 0 else pts[-1] - pts[-2]); t.normalize()
        u = up if abs(t.dot(up)) < .95 else Vector((1, 0, 0)); s = t.cross(u).normalized(); v = s.cross(t)
        if flat: ring = [bm.verts.new(p + s * a * flat[0] / 2 + v * b * flat[1] / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        else: ring = [bm.verts.new(p + s * math.cos(a) * r + v * math.sin(a) * r) for a in [2 * math.pi * k / seg for k in range(seg)]]
        rings.append(ring)
    m = len(rings[0])
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(m):
            f = bm.faces.new((A[k], A[(k + 1) % m], B[(k + 1) % m], B[k])); f.material_index = mi; f.smooth = not flat
    if not closed:
        for f in (bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])): f.material_index = mi

def addlathe(bm, prof, c=(0, 0, 0), seg=24, mi=0, a0=0, a1=2 * math.pi, capb=False, capt=False):
    full = abs(a1 - a0 - 2 * math.pi) < 1e-4; n = seg if full else seg + 1; rows = []
    for r, z in prof: rows.append([bm.verts.new((c[0] + math.cos(a0 + (a1 - a0) * i / seg) * r, c[1] + math.sin(a0 + (a1 - a0) * i / seg) * r, c[2] + z)) for i in range(n)])
    l = bm.loops.layers.uv.verify()
    for k in range(len(rows) - 1):
        for i in range(seg):
            j = (i + 1) % n
            f = bm.faces.new((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i])); f.material_index = mi; f.smooth = True
            for lp, (a, b) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): lp[l].uv = (a / seg, prof[b][1])
    if capb and full: f = bm.faces.new(rows[0][::-1]); f.material_index = mi
    if capt and full: f = bm.faces.new(rows[-1]); f.material_index = mi

def addcushion(bm, c, s, puff=.5, nx=14, ny=14, rot=None, mi=0, seed=0, wrinkle=.006, corner=.06):
    """pillow / cushion. s=(w,d,h). puff 0 = boxy, 1 = pillow"""
    M = Matrix.Translation(c) @ (Euler(rot).to_matrix().to_4x4() if rot else Matrix()); w, d, h = s; grids = []
    for side in (1, -1):
        g = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                u, v = i / nx * 2 - 1, j / ny * 2 - 1
                e = (1 - abs(u) ** 4) * (1 - abs(v) ** 4) if puff < .6 else (1 - u * u) * (1 - v * v)
                prof = max(e, 0) ** (.28 if puff < .6 else .55)
                pull = 1 - (corner * (abs(u) ** 2 * (1 - abs(v)) * 0 + (1 - abs(u)) * 0)) - (.10 * puff * (1 - abs(u * v)) * max(abs(u), abs(v)) ** 6)
                x, y = u * w / 2 * pull, v * d / 2 * pull; z = side * h / 2 * prof
                nz = mnoise.noise(Vector((x * 9 + seed, y * 9, seed * 1.7))) * wrinkle * prof + mnoise.noise(Vector((x * 26 + seed, y * 22, seed))) * wrinkle * .35 * prof
                row.append(bm.verts.new(M @ Vector((x, y, z + nz * side)))) if not (side == -1 and (i in (0, nx) or j in (0, ny))) else row.append(grids[0][j][i])
            g.append(row)
        grids.append(g)
        for j in range(ny):
            for i in range(nx):
                q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]); f = bm.faces.new(q if side == 1 else q[::-1]); f.smooth = True; f.material_index = mi

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o

def inst(src, name, loc, rz=0, jitter=0):
    """real copy of a built object (own mesh so it can carry its own baked light)"""
    o = src.copy(); o.data = src.data.copy(); o.name = name; bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') ; o.hide_render = False; o.hide_viewport = False; return o

def light(kind, loc, energy, color, size=.05, rot=None, spot=None, blend=.6, name="L", sx=None, sy=None):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == 'AREA':
        l.size = size
        if sy: l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = spot; l.spot_blend = blend
    o = bpy.data.objects.new(name, l); o.location = loc
    if rot: o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o); return o
def kelvin(t):
    t /= 100; r = 255 if t <= 66 else 329.7 * ((t - 60) ** -.1332); g = 99.47 * math.log(t) - 161.1 if t <= 66 else 288.1 * ((t - 60) ** -.0755); b = 255 if t >= 66 else (0 if t <= 19 else 138.5 * math.log(t - 10) - 305)
    return tuple(max(0, min(255, c)) / 255 ** 1 for c in (r, g, b)) if False else tuple((max(0, min(255, c)) / 255) ** 2.2 for c in (r, g, b))
