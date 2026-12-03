import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib, furniture as F
import numpy as np
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; M = F.materials()
WL, WR, YF, YB, CEIL = -2.04, 1.92, -3.10, 8.04, 2.89        # measured shell
TZ, PZ, RZ = -.40, -.72, -.80                                # terrace, pavement, road heights

# =========================================================== FLOOR (tile by tile, pattern columns measured from the ortho photo)
def floor():
    t = .2; bm = bmesh.new(); gap = .0018
    cols = [.69 * x for x in (1.71, .54, -.33, -1.79, -2.66)]      # centres of patterned pairs (x)
    cols = sorted(c - t / 2 for c in cols)                          # left edges
    z0 = 3.52 * .69 - .2                                            # a row start (y)
    y1 = 4.72; rows = []; k = -20
    while z0 + k * .4 < y1:
        a = z0 + k * .4
        if a + .4 > YF: rows.append((max(a, YF), min(a + .4, y1), k % 2 == 0, a))
        k += 1
    def tile(x0, x1, y0, y1, mi):
        x0, x1 = max(x0, WL), min(x1, WR)
        if x1 - x0 < .012 or y1 - y0 < .012: return
        f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in ((x0 + gap, y0 + gap), (x1 - gap, y0 + gap), (x1 - gap, y1 - gap), (x0 + gap, y1 - gap))]); f.material_index = mi; f[rl] = R.randrange(4)
    rl = bm.faces.layers.int.new("rot")
    for ya, yb, pat, a in rows:
        edges = [WL - 1.0] + cols + [WR + .6]
        for i, e in enumerate(edges[:-1]):
            x = e; nx = edges[i + 1]
            if pat and i > 0:
                for s in (0, 1):
                    y0, y2 = max(a + s * t, ya), min(a + s * t + t, yb)
                    if y2 > y0: tile(x, x + t, y0, y2, 4)
                x += t
            while x < nx - .01: w = min(.4, nx - x); tile(x, x + w, ya, yb, R.randrange(4)); x += w
    me_uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        s = .2 if f.material_index == 4 else .4; r = f[rl] if f.material_index != 4 else 0; c0 = f.loops[0].vert.co
        for l in f.loops:
            u, v = (l.vert.co.x - c0.x) / s, (l.vert.co.y - c0.y) / s
            for _ in range(r): u, v = 1 - v, u
            l[me_uv].uv = (u, v)
    obj("floor", bm, [M[f"slate{i}"] for i in range(4)] + [M["pattern"]], keepuv=True)
    quad("grout", [(WL, YF - .1, -.002), (WR, YF - .1, -.002), (WR, y1, -.002), (WL, y1, -.002)], M["grout"], g="ST", uv=None)
    quad("terracotta", [(WL, y1, 0), (WR, y1, 0), (WR, YB, 0), (WL, YB, 0)], M["terracotta"], uv=None)
floor()

# =========================================================== SHELL
def wall_panel(name, pts, m, g="LM", zone="in"): return quad(name, pts, m, g, zone, uv=None)
wall_panel("wallL", [(WL, YB, 0), (WL, YF, 0), (WL, YF, CEIL), (WL, YB, CEIL)][::-1], M["plaster"])
wall_panel("wallR", [(WR, YF, 0), (WR, YB, 0), (WR, YB, CEIL), (WR, YF, CEIL)][::-1], M["plaster"])
wall_panel("wallB", [(WR, YB, 0), (WL, YB, 0), (WL, YB, CEIL), (WR, YB, CEIL)][::-1], M["plaster"])
wall_panel("ceil", [(WL, YF, CEIL), (WL, YB, CEIL), (WR, YB, CEIL), (WR, YF, CEIL)], M["ceiling"])
# cove radius between walls and ceiling (the real plaster is hand rounded)
for nm, x, sx in (("coveL", WL, 1), ("coveR", WR, -1)):
    bm = bmesh.new(); n = 6; r = .07; rows = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n; px = x + sx * (r - r * math.cos(a)); pz = CEIL - r + r * math.sin(a); rows.append((bm.verts.new((px, YF, pz)), bm.verts.new((px, YB, pz))))
    for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]) if sx > 0 else (a[1], a[0], b[0], b[1]))
    obj(nm, bm, M["ceiling"], smooth=True)
FL, FR = -1.77, 1.61; FT = 2.66; TR_ = 2.09            # green frame opening, top, transom
for zone, y, flip in (("in", YF, 0), ("out", YF - .16, 1)):
    L0, R0 = (WL, WR) if zone == "in" else (-2.42, 2.12)
    for i, (a, b, c, d) in enumerate(((L0, FL, 0, CEIL), (FR, R0, 0, CEIL), (FL, FR, FT, CEIL))):
        p = [(b, y, c), (a, y, c), (a, y, d), (b, y, d)]; wall_panel(f"front{zone}{i}", p if not flip else p[::-1], M["plaster"] if zone == "in" else M["whitewall"], zone=zone)
for x, s in ((FL, 1), (FR, -1)): p = [(x, YF - .16, 0), (x, YF, 0), (x, YF, FT), (x, YF - .16, FT)]; wall_panel("rev", p if s > 0 else p[::-1], M["plaster"])
wall_panel("rev3", [(FL, YF - .16, FT), (FL, YF, FT), (FR, YF, FT), (FR, YF - .16, FT)][::-1], M["plaster"])
box("beam1", WL - .02, WR + .02, .52, .82, 2.64, CEIL + .05, M["ceiling"], bevel=.035, seg=3)
box("beam2", WL - .02, WR + .02, 4.58, 4.86, 2.66, CEIL + .05, M["ceiling"], bevel=.035, seg=3)
for x0, x1, y0, y1 in ((WL, WL + .012, YF, 4.7), (WR - .012, WR, YF, 4.7)): box("skirt", x0, x1, y0, y1, 0, .085, M["terracotta"])

# conduits + brass cans on the ceiling
bm = bmesh.new()
for y in (-1.9, 1.55, 3.95):
    addrod(bm, (WL + .25, y, CEIL - .012), (WR - .25, y, CEIL - .012), .011, 8)
    for x in (WL + .42, WR - .42):
        addlathe(bm, [(.034, CEIL - .10), (.036, CEIL - .012)], c=(x, y - .05, 0), seg=16, mi=1); addlathe(bm, [(0, CEIL - .085), (.034, CEIL - .10)], c=(x, y - .05, 0), seg=16, mi=2)
for x in (WL + .42, WR - .42): addrod(bm, (x, -1.9, CEIL - .012), (x, .5, CEIL - .012), .011, 8); addrod(bm, (x, .85, CEIL - .012), (x, 3.95, CEIL - .012), .011, 8)
addrod(bm, (-.06, 1.2, CEIL - .012), (-.06, 1.55, CEIL - .012), .011, 8)
for y in (1.2, -.9): addlathe(bm, [(.05, CEIL - .03), (.07, CEIL - .02), (.07, CEIL)], c=(-.06, y, 0), seg=18)
addrod(bm, (-1.5, 5.45, CEIL - .012), (1.15, 5.45, CEIL - .012), .010, 8); addrod(bm, (1.15, 5.45, CEIL - .012), (1.5, 6.1, CEIL - .012), .010, 8)
addbox(bm, (.3, 6.3, CEIL - .012), (2.6, .035, .024), mi=3)
for x in (-.75, -.1, .5, 1.1): addlathe(bm, [(.030, CEIL - .20), (.032, CEIL - .05)], c=(x, 6.3, 0), seg=14, mi=3, capb=True); addrod(bm, (x, 6.3, CEIL - .06), (x, 6.3, CEIL - .02), .012, 6, mi=3)
obj("conduits", bm, [M["ceiling"], M["brass"], M["black"], M["white"]], "VC")

# =========================================================== BUILT-IN BENCHES (curved plaster)
def bench(name, side, y0, y1, depth=.48, h=.44):
    bm = bmesh.new(); x0 = WL if side < 0 else WR; s = -side; r = .24; pts = []
    n = 8
    for i in range(n + 1): a = math.pi / 2 * i / n; pts.append((x0 + s * (depth - r + r * math.sin(a)), y0 + r - r * math.cos(a)))
    mid = 6
    for i in range(1, mid): t = i / mid; pts.append((x0 + s * (depth + .02 * math.sin(t * 6.28)), y0 + r + (y1 - y0 - 2 * r) * t))
    for i in range(n + 1): a = math.pi / 2 * i / n; pts.append((x0 + s * (depth - r + r * math.cos(a)), y1 - r + r * math.sin(a)))
    lo = [bm.verts.new((x, y, .0)) for x, y in pts]; mi_ = [bm.verts.new((x, y, h - .035)) for x, y in pts]; e = [bm.verts.new((x - s * .02, y, h - .008)) for x, y in pts]
    top = [bm.verts.new((x - s * .05, y, h)) for x, y in pts]; wall = [bm.verts.new((x0, y, h)) for x, y in pts]
    for A, B in ((lo, mi_), (mi_, e), (e, top), (top, wall)):
        for i in range(len(pts) - 1):
            f = bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]) if s > 0 else (A[i + 1], A[i], B[i], B[i + 1])); f.smooth = True
    o = obj(name, bm, M["bench"]); COL.append(["box", min(x0, x0 + s * depth), max(x0, x0 + s * depth), y0, y1]); return o
bench("benchL1", -1, -2.65, -.95); bench("benchL2", -1, 2.83, 4.30); bench("benchR", 1, -.40, 1.40)

# =========================================================== FURNITURE
P = dict(black=F.black_chair(M), leather=F.leather_lounge(M), cane=F.cane_lounge(M), tub=F.tub_chair(M), rope=F.rope_chair(M), round=F.round_table(M), sround=F.round_table(M, .30, .78, "P_sround"), wt=F.wood_table(M), drum=F.drum_table(M),
         fiddle=F.fiddle(M), fiddle2=F.fiddle(M, 9, 1.05), pothos=F.pothos(M), drac=F.blades(M, 3, 3, 1.15), drac2=F.blades(M, 8, 4, .8, 22, .34, "P_drac2"), palm=F.palm(M))
d = math.radians
def put(k, x, y, deg, rad=.30, z=0, zone="in"):
    o = inst(P[k], f"{k}_{len(bpy.data.objects)}", (x, y, z), d(deg)); o["zone"] = zone
    if rad: COL.append(["cyl", x, y, rad])
    return o
def table(x, y): inst(P["wt"], "wt", (x, y, 0)); COL.append(["box", x - .35, x + .35, y - .62, y + .62])
# prototypes face +y ; rotation is counter-clockwise
table(-1.30, -1.80); put("black", -.58, -2.15, 90, .31); put("black", -.58, -1.38, 88, .31)
put("round", -1.45, .05, 0, .30); put("rope", -1.50, -.62, 8, .28); put("rope", -.84, .22, 104, .28); put("rope", -1.38, .76, 172, .28)
put("round", -1.60, 2.10, 0, .30); put("tub", -1.58, 1.45, 10, .28); put("tub", -1.50, 2.66, 165, .24); put("leather", -.88, 2.12, 96, .31)
table(-1.20, 3.62); put("black", -.40, 3.30, 90, .31); put("black", -.40, 4.02, 92, .31)
put("cane", 1.42, -2.22, 6, .30); put("drum", 1.52, -1.50, 0, .25); put("cane", 1.45, -.86, 176, .30)
table(1.06, .20); put("black", .34, -.16, -90, .31); put("black", .34, .60, -88, .31)
put("round", 1.42, 2.98, 0, .28); put("tub", .80, 3.05, -84, .27); put("leather", 1.36, 2.18, 4, .30); put("leather", 1.50, 3.78, 176, .28)
put("sround", 1.46, 4.80, 0, .27)
put("fiddle", 1.55, -2.80, 0, .20); put("fiddle2", 1.15, -2.86, 40, .18); put("pothos", -1.15, -2.80, 0, .22); put("pothos", -1.62, -2.82, 70, .22); put("drac", 1.66, 1.72, 0, .15)

# =========================================================== COUNTER
CY, CT = 5.20, 1.20; DX0, DX1, DZ0 = .13, .93, .58
def counter():
    bm = bmesh.new(); r = .18; n = 8; pts = []           # plan outline: staff side -> round corner -> front
    pts.append((-1.38, YB - .6 - .0)); pts.append((-1.38, CY + r))
    for i in range(1, n + 1): a = math.pi / 2 * i / n; pts.append((-1.38 + r - r * math.cos(a), CY + r - r * math.sin(a)))
    pts[0] = (-1.38, CY + .55); u = [0]
    for a, b in zip(pts, pts[1:]): u.append(u[-1] + math.dist(a, b))
    l = bm.loops.layers.uv.new("UVMap"); ux = u[-1]
    def strip(ps, us, z0, z1):
        lo = [bm.verts.new((x, y, z0)) for x, y in ps]; hi = [bm.verts.new((x, y, z1)) for x, y in ps]
        for i in range(len(ps) - 1):
            f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i])); f.smooth = len(ps) > 3
            for lp, (a, b) in zip(f.loops, ((us[i], z0), (us[i + 1], z0), (us[i + 1], z1), (us[i], z1))): lp[l].uv = (a / 1.2, b / 1.2)
    strip(pts, u, 0, CT)
    xs = pts[-1][0]; strip([(xs, CY), (DX0, CY)], [ux, ux + DX0 - xs], 0, CT); strip([(DX0, CY), (DX1, CY)], [ux + DX0 - xs, ux + DX1 - xs], 0, DZ0); strip([(DX1, CY), (WR, CY)], [ux + DX1 - xs, ux + WR - xs], 0, CT)
    strip([(DX1, CY + .10), (DX1, CY)], [.03, .13], DZ0, CT)        # tiled reveal by the fridge
    obj("counterF", bm, M["kitkat"], keepuv=True)
    box("dledge", DX0, DX1, CY + .001, CY + .12, DZ0 - .02, DZ0, M["kitkat"])
    bm = bmesh.new(); ov = .035; out = [(-1.38 - ov, CY + .58), (-1.38 - ov, CY + r)] + [(-1.38 + r - (r + ov) * math.cos(a), CY + r - (r + ov) * math.sin(a)) for a in [math.pi / 2 * i / n for i in range(1, n + 1)]] + [(DX0 + .01, CY - ov), (DX0 + .01, CY + .58)]
    f = bm.faces.new([bm.verts.new((x, y, CT + .03)) for x, y in out]); f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]; bmesh.ops.translate(bm, vec=(0, 0, -.03), verts=[v for v in ex if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj("ctopL", bm, M["top"])
    box("ctopR", DX1 - .01, WR, CY - .035, CY + .55, CT, CT + .03, M["top"], bevel=.004)
    box("cbackL", -1.36, DX0, CY + .50, CY + .52, 0, CT, M["greyp"]); box("cbackR", DX1, WR, CY + .50, CY + .52, 0, CT, M["greyp"])
    # refrigerated display
    bm = bmesh.new(); x0, x1, y0, y1, z0, z1 = DX0 + .012, DX1 - .012, CY + .035, CY + .56, DZ0, CT + .04; t = .035
    for x in (x0, x1 - t): addbox(bm, (x + t / 2, y0 + .012, (z0 + z1) / 2), (t, .024, z1 - z0))
    addbox(bm, ((x0 + x1) / 2, y0 + .012, z1 - .03), (x1 - x0, .024, .06)); addbox(bm, ((x0 + x1) / 2, (y0 + y1) / 2, z1 + .004), (x1 - x0, y1 - y0, .012)); addbox(bm, (x0 - .003, (y0 + y1) / 2, (z0 + z1) / 2), (.01, y1 - y0, z1 - z0)); addbox(bm, (x1 + .003, (y0 + y1) / 2, (z0 + z1) / 2), (.01, y1 - y0, z1 - z0))
    obj("dframe", bm, M["blackgl"], "VC")
    quad("dpic", [(x0 + t, y0 + .16, z0 + .01), (x1 - t, y0 + .16, z0 + .01), (x1 - t, y0 + .16, z1 - .05), (x0 + t, y0 + .16, z1 - .05)], mat("display", etex="display.png", estr=1.1), "EM")
    for x, s in ((x0 + t, 1), (x1 - t, -1)): p = [(x, y0 + .02, z0), (x, y0 + .16, z0), (x, y0 + .16, z1 - .04), (x, y0 + .02, z1 - .04)]; quad("dside", p[::-1] if s > 0 else p, mat("dside", emit=(.62, .80, 1), estr=.55), "EM", uv=None)
    quad("dbot", [(x0 + t, y0 + .02, z0 + .006), (x1 - t, y0 + .02, z0 + .006), (x1 - t, y0 + .16, z0 + .006), (x0 + t, y0 + .16, z0 + .006)], mat("dbot", emit=(.62, .80, 1), estr=.7), "EM", uv=None)
    quad("dglass", [(x0 + t, y0 + .005, z0), (x1 - t, y0 + .005, z0), (x1 - t, y0 + .005, z1 - .06), (x0 + t, y0 + .005, z1 - .06)], mat("glass", (.9, .95, 1), .03, alpha=.10), "GL", uv=None)
    COL.append(["box", -1.40, WR, CY - .02, CY + .6])
counter()

# =========================================================== BACK BAR
box("backbar", WL, 1.0, 7.46, YB, 0, .86, M["greyp"]); box("backtop", WL, 1.0, 7.43, YB, .86, .90, M["top"])
quad("splash", [(WR, YB - .012, .90), (WL, YB - .012, .90), (WL, YB - .012, 1.52), (WR, YB - .012, 1.52)][::-1], M["splash"], uv=None)
quad("splashL", [(WL + .012, YB, .90), (WL + .012, 6.9, .90), (WL + .012, 6.9, 1.46), (WL + .012, YB, 1.46)][::-1], M["splash"], uv=None)
CZ0, CZ1, CYF = 1.52, 2.18, 7.72
def cab(x0, x1):
    box("cab", x0, x1, CYF, YB, CZ0, CZ1, M["greyp"], "VC", bevel=.004); w = .05
    bm = bmesh.new()
    for a, b, c, e in ((x0 + .05, x0 + .05 + w, CZ0 + .06, CZ1 - .06), (x1 - .05 - w, x1 - .05, CZ0 + .06, CZ1 - .06), (x0 + .05, x1 - .05, CZ0 + .06, CZ0 + .06 + w), (x0 + .05, x1 - .05, CZ1 - .06 - w, CZ1 - .06)): addbox(bm, ((a + b) / 2, CYF - .012, (c + e) / 2), (b - a, .02, e - c))
    obj("cabf", bm, M["woodo"], "VC"); quad("cabr", [(x0 + .1, CYF - .006, CZ0 + .11), (x1 - .1, CYF - .006, CZ0 + .11), (x1 - .1, CYF - .006, CZ1 - .11), (x0 + .1, CYF - .006, CZ1 - .11)], M["rattan"], "VC", uv=None)
cab(WL + .03, WL + .37); cab(WL + .375, WL + .70); cab(-.55, -.23); cab(-.225, .10)
X0, X1 = WL + .705, -.555
for a in ((X0, X0 + .02, CZ0, CZ1), (X1 - .02, X1, CZ0, CZ1)): box("shs", a[0], a[1], CYF, YB, a[2], a[3], M["white"], "VC")
for z in (CZ0, CZ1 - .02, (CZ0 + CZ1) / 2 - .01): box("shh", X0, X1, CYF, YB, z, z + .02, M["white"], "VC")
quad("shelfpic", [(X0 + .02, CYF + .10, CZ0 + .01), (X1 - .02, CYF + .10, CZ0 + .01), (X1 - .02, CYF + .10, CZ1 - .015), (X0 + .02, CYF + .10, CZ1 - .015)], mat("shelf", etex="shelf.png", estr=1.15), "EM")

# espresso machine, grinder, buckets, glasses
bm = bmesh.new()
addbox(bm, (-1.35, 7.66, 1.14), (.72, .46, .34), mi=0); addbox(bm, (-1.35, 7.50, .99), (.76, .34, .06), mi=1); addbox(bm, (-1.35, 7.66, 1.33), (.70, .42, .03), mi=1)
for x in (-1.52, -1.2): addrod(bm, (x, 7.42, 1.08), (x, 7.42, 1.15), .035, 14, mi=1); addrod(bm, (x, 7.42, 1.09), (x, 7.26, 1.06), .014, 8, mi=2)
for x in (-1.66, -1.04): addtube(bm, [(x, 7.44, 1.15), (x, 7.38, 1.12), (x, 7.36, 1.0)], .006, 6, mi=1)
for i in range(7): addlathe(bm, [(.028, 1.345), (.036, 1.42)], c=(-1.63 + i * .095, 7.64, 0), seg=14, mi=[0, 4, 0, 5, 0, 4, 0][i], capb=True)
addbox(bm, (-1.82, 7.66, 1.05), (.16, .22, .30), mi=2); addlathe(bm, [(.04, 1.2), (.075, 1.40), (.078, 1.42)], c=(-1.82, 7.66, 0), seg=16, mi=3)
addlathe(bm, [(.13, .90), (.15, 1.14), (.155, 1.16), (.15, 1.17), (0, 1.17)], c=(-.02, 7.70, 0), seg=24, mi=0); addlathe(bm, [(.04, 1.17), (.06, 1.36)], c=(-.10, 7.72, 0), seg=16, mi=0, capt=True)
for x, h in ((.13, .22), (.02, .20)): addlathe(bm, [(.045, .90), (.06, .90 + h)], c=(x, 7.55, 0), seg=16, mi=0)
for i in range(6): addlathe(bm, [(.026, .90), (.030, 1.0)], c=(.30 + i * .07, 7.72 + .05 * (i % 2), 0), seg=12, mi=3)
for i in range(5): addlathe(bm, [(.035, .9), (.035, 1.08), (.012, 1.13), (.012, 1.17)], c=(.32 + i * .085, 7.60, 0), seg=12, mi=[2, 6, 2, 5, 2][i], capt=True)
addbox(bm, (.82, 7.70, 1.02), (.18, .14, .22), mi=6)
obj("barstuff", bm, [M["steel"], M["steel"], M["black"], M["glassy"], M["cup"] if "cup" in M else M["skin"], M["splash"], M["red"]], "VC")
quad("todd", [(-.11, 7.555, 1.0), (.07, 7.555, 1.0), (.07, 7.555, 1.1), (-.11, 7.555, 1.1)], M["leaf2"], "VC", uv=None)
# black air-fryer + socket against the right wall, under-counter shelf
bm = bmesh.new(); addbox(bm, (1.36, 6.05, 1.19), (.27, .30, .30), mi=0, taper=.92); obj("fryer", bm, M["blackgl"], "VC"); box("rshelf", 1.0, WR, 5.75, 6.3, .98, 1.04, M["woodo"], "VC")

# =========================================================== COUNTER-TOP PROPS
ZT = CT + .03; bm = bmesh.new()
addbox(bm, (-1.02, CY + .16, ZT + .015), (.28, .11, .03), mi=0); addbox(bm, (-1.02, CY + .165, ZT + .215), (.262, .016, .375), rot=(d(-6), 0, 0), mi=0)
addlathe(bm, [(.06, 0), (.082, .05), (.078, .13), (.07, .14), (.065, .12)], c=(-1.27, CY + .2, ZT), seg=12, mi=0, capb=True)
addbox(bm, (-.09, CY + .13, ZT + .06), (.13, .14, .12), mi=1); addbox(bm, (-.09, CY + .13, ZT + .10), (.10, .10, .10), mi=2)
for i in range(16): addrod(bm, (-.16 + R.uniform(-.03, .03), CY + .24 + R.uniform(-.02, .02), ZT + .02), (-.16 + R.uniform(-.05, .05), CY + .24, ZT + .23 + R.uniform(-.02, .01)), .004, 5, mi=0)
addlathe(bm, [(.045, 0), (.05, .14)], c=(-.16, CY + .24, ZT), seg=16, mi=1, capb=True); addlathe(bm, [(.045, 0), (.05, .12)], c=(-.27, CY + .22, ZT), seg=16, mi=3, capb=True)
for i in range(12): addrod(bm, (-.27 + R.uniform(-.02, .02), CY + .22 + R.uniform(-.02, .02), ZT + .05), (-.27 + R.uniform(-.035, .035), CY + .22, ZT + .19), .004, 5, mi=6)
addlathe(bm, [(.028, 0), (.037, .085), (.04, .09), (.036, .10), (0, .115)], c=(-.55, CY + .16, ZT), seg=18, mi=7, capb=True)
for x, w, h, m_ in ((-.40, .075, .11, 2), (-.30, .085, .09, 8)): addbox(bm, (x, CY + .14, ZT + h / 2 + .01), (w, .006, h), rot=(d(-12), 0, 0), mi=m_)
addbox(bm, (-.75, CY + .13, ZT + .006), (.15, .075, .010), mi=1)
# right counter: key-ring stand, flowers, cards, chalk board
addrod(bm, (1.10, CY + .14, ZT), (1.10, CY + .14, ZT + .34), .004, 6, mi=1); addbox(bm, (1.10, CY + .14, ZT + .012), (.14, .07, .024), mi=6)
for z, w in ((.34, .20), (.28, .12)): addrod(bm, (1.10 - w, CY + .14, ZT + z), (1.10 + w, CY + .14, ZT + z), .003, 6, mi=1)
def flower(c, r, mi, cm=9):
    for i in range(6): a = i * 1.047; addlathe(bm, [(0, -r * .4), (r * .6, -r * .2), (r * .62, r * .2), (0, r * .4)], c=(c[0] + math.cos(a) * r * .55, c[1], c[2] + math.sin(a) * r * .55), seg=8, mi=mi)
    addlathe(bm, [(0, -r * .4), (r * .5, 0), (0, r * .4)], c=(c[0], c[1] - r * .25, c[2]), seg=8, mi=cm)
for x, z, m_ in ((.93, .25, 9), (1.03, .26, 10), (1.17, .25, 11), (1.25, .27, 12)): addrod(bm, (x, CY + .14, ZT + .34), (x, CY + .14, ZT + z), .0015, 4, mi=1); flower((x, CY + .13, ZT + z - .03), .035, m_)
addbox(bm, (1.45, CY + .15, ZT + .10), (.15, .012, .20), rot=(d(-8), 0, 0), mi=8); addlathe(bm, [(.085, 0), (.10, .15)], c=(1.68, CY + .2, ZT), seg=16, mi=2, capb=True)
for i in range(11): a = i * 2.4; x, y, z = 1.68 + math.cos(a) * .10, CY + .2 + math.sin(a) * .08, ZT + .17 + .16 * R.random(); addrod(bm, (1.68, CY + .2, ZT + .1), (x, y, z), .003, 4, mi=13); flower((x, y, z), .038, [12, 12, 9, 12][i % 4])
for i in range(12): a = i * 2.1; leafmesh_ = F.leafmesh(bm, (1.68, CY + .2, ZT + .14), (math.cos(a), math.sin(a), .5), .13, .05, .3, 13)
addbox(bm, (1.28, CY + .10, ZT + .045), (.09, .01, .08), mi=1)
# cake domes on the fridge
for x in (.48, .78):
    addlathe(bm, [(.06, 0), (.065, .01), (.05, .02), (.055, .035), (.045, .05), (.055, .065), (.045, .08), (.05, .09)], c=(x, CY + .33, CT + .05), seg=18, mi=14); addlathe(bm, [(0, .09), (.145, .09), (.15, .10), (.145, .112), (0, .112)], c=(x, CY + .33, CT + .05), seg=26, mi=5)
    for i in range(6 if x > .6 else 2): a = i * 1.05; addlathe(bm, [(0, -.02), (.045, -.01), (.05, .015), (.03, .035), (0, .04)], c=(x + math.cos(a) * .065, CY + .33 + math.sin(a) * .065, CT + .19 + (.03 if i % 2 else 0)), seg=12, mi=15)
    addlathe(bm, [(0, .268), (.014, .272), (.016, .285), (0, .298)], c=(x, CY + .33, CT + .05), seg=10, mi=14)
# laptop + QR stand
addbox(bm, (.22, CY + .30, CT + .155), (.31, .008, .21), rot=(d(14), 0, d(-8)), mi=14); addbox(bm, (.21, CY + .39, CT + .055), (.31, .2, .012), rot=(0, 0, d(-8)), mi=14)
addbox(bm, (.22, CY + .12, CT + .135), (.085, .012, .17), rot=(d(-8), 0, 0), mi=16); addbox(bm, (.22, CY + .113, CT + .145), (.06, .006, .06), rot=(d(-8), 0, 0), mi=2)
obj("props", bm, [M["white"], M["black"], M["paper"], M["kraft"], M["pot"], M["woodd"], M["woodo"], M["skin"], M["paper"], mat("yel", (.65, .38, .04), .8), mat("teal", (.2, .45, .40), .8), mat("blu", (.03, .06, .35), .8), M["red"], M["leaf2"], M["steel"], M["bread"], mat("navy", (.02, .05, .16), .4)], "VC")
pm = (-1.02, CY + .155)
bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); Mx = Matrix.Translation((-1.02, CY + .165, ZT + .215)) @ Euler((d(-6), 0, 0)).to_matrix().to_4x4()
f = bm.faces.new([bm.verts.new(Mx @ Vector(p)) for p in ((-.122, -.0095, -.178), (.122, -.0095, -.178), (.122, -.0095, .178), (-.122, -.0095, .178))])
for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[l].uv = c
obj("menu", bm, mat("menu", etex="menu.png", estr=.75), "EM", keepuv=True)
bm = bmesh.new()
for i in range(13): a = i * 2.4; F.leafmesh(bm, (-1.27, CY + .2, ZT + .12), (math.cos(a), math.sin(a), 1.1 + .6 * (i % 3)), .19 + .06 * (i % 2), .075, .5, i % 2)
obj("cplant", bm, [mat("pinkleaf", (.32, .10, .11), .5), M["leaf3"]], "VC")
for x in (.48, .78):
    bm = bmesh.new(); addlathe(bm, [(.142, .112), (.142, .19), (.125, .23), (.08, .262), (0, .27)], c=(x, CY + .33, CT + .05), seg=26); obj("dome", bm, mat("glass"), "GL")

# small round table props: speaker, basket, plaque, cards, extinguisher, cables
bm = bmesh.new(); tx, ty, tz = 1.46, 4.80, .78
addbox(bm, (tx + .13, ty + .02, tz + .085), (.26, .13, .16), rot=(0, 0, d(-24)), mi=0); addbox(bm, (tx + .13, ty + .02, tz + .085), (.262, .115, .14), rot=(0, 0, d(-24)), mi=1)
addlathe(bm, [(.075, 0), (.085, .03), (.088, .09), (.082, .09), (.075, .03)], c=(tx - .10, ty - .06, tz), seg=20, mi=2, capb=True)
for i in range(6): a = i * 1.05; flower((tx - .10 + math.cos(a) * .045, ty - .06 + math.sin(a) * .045, tz + .10), .028, 3 + i % 3, 0)
addbox(bm, (tx - .17, ty + .10, tz + .085), (.12, .008, .17), rot=(d(-8), 0, d(20)), mi=1)
addlathe(bm, [(0, -.012), (.115, -.012), (.12, 0), (.115, .012), (0, .012)], c=(0, 0, 0), seg=28, mi=6)
for v in bm.verts:
    if v.co.length < .13: v.co = Vector((tx + .02 + v.co.x, ty + .15 - v.co.z + v.co.y * .12, tz + .20 + v.co.y))
addlathe(bm, [(.055, 0), (.055, .32), (.02, .38), (.02, .42)], c=(WR - .10, 5.04, 0), seg=16, mi=5, capt=True)
addtube(bm, [(WR - .01, 4.35, .42), (WR - .05, 4.45, .2), (WR - .12, 4.6, .03), (WR - .2, 4.7, .1), (tx + .15, ty, tz)], .006, 6, mi=1)
obj("rtprops", bm, [M["brass"], M["black"], M["rope"], M["red"], mat("blu"), M["red"], M["woodd"]], "VC")
# bin, heater (blue glow), switchboards, ACs, wall medallions
# (the bin by the counter gap was removed so the passage behind the counter is clear)
bm = bmesh.new(); addbox(bm, (WL + .10, 6.95, .14), (.16, .36, .26), mi=0); addbox(bm, (WL + .184, 6.95, .14), (.004, .30, .18), mi=1); obj("heater", bm, [M["white"], mat("blueglow", emit=(.05, .12, 1), estr=2.5)], "EM")
bm = bmesh.new()
for x, s, y, z, w, h in ((WL, 1, 4.60, 1.18, .24, .15), (WL, 1, 4.62, .62, .16, .07), (WL, 1, 1.75, .62, .15, .07), (WR, -1, 4.30, .55, .16, .07), (WL, 1, -2.72, 1.28, .16, .12), (WL, 1, -2.72, .75, .16, .06), (WR, -1, -2.55, 1.30, .18, .09), (WR, -1, 5.9, 1.45, .2, .14)): addbox(bm, (x + s * .008, y, z), (.016, w, h), mi=0)
addbox(bm, (WL + .012, -2.72, 1.58), (.02, .22, .16), mi=2); addbox(bm, (WL + .05, 4.58, 1.12), (.06, .05, .08), mi=1); addbox(bm, (WR - .05, -2.55, 1.27), (.06, .05, .08), mi=1)
obj("switches", bm, [M["blackgl"], M["white"], M["steel"]], "VC")
for yc in (2.62, -1.15):
    bm = bmesh.new(); addbox(bm, (WR - .11, yc, 2.52), (.22, 1.0, .29), mi=0); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.03, segments=3, affect='EDGES'); addbox(bm, (WR - .19, yc, 2.395), (.10, .86, .03), mi=1); addbox(bm, (WR - .222, yc + .38, 2.5), (.004, .07, .12), mi=2); obj("ac", bm, [M["white"], M["black"], M["leaf2"]], "VC")
bm = bmesh.new()
for x, s, y, z in ((WL, 1, 1.2, 2.06), (WR, -1, -.15, 2.0), (WL, 1, -2.0, 2.12)):
    for r in (.05, .033): addtube(bm, [(x + s * .004, y + math.cos(a) * r, z + math.sin(a) * r) for a in [i * .449 for i in range(14)]], .0035, 4, closed=True)
    for i in range(6): a = i * 1.047; addtube(bm, [(x + s * .004, y, z), (x + s * .004, y + math.cos(a) * .03, z + math.sin(a) * .03)], .003, 4)
obj("medal", bm, M["bench"], "VC")
# peeled plaster scars seen on the right wall
for (y, z, w, h) in ((3.35, 1.36, .30, .035), (3.02, 1.38, .16, .022), (2.5, 1.38, .22, .028), (2.2, 1.18, .05, .16), (.35, 1.30, .12, .05), (-1.65, .95, .10, .34), (-1.72, 1.45, .16, .03), (.9, .62, .4, .07)):
    bm = bmesh.new(); n = 14; vs = [bm.verts.new((WR - .0015, y + math.cos(i / n * 6.283) * w / 2 * R.uniform(.6, 1.1), z + math.sin(i / n * 6.283) * h / 2 * R.uniform(.6, 1.1))) for i in range(n)]; f = bm.faces.new(vs); f.normal_update()
    if f.normal.x > 0: f.normal_flip()
    obj("scar", bm, mat("scar", (.42, .38, .33) if R.random() < .6 else (.3, .22, .16), .95), "VC")

# =========================================================== LAMPS
warm = kelvin(3300); SH = mat("shade", rough=.8, tex="jute.png", uv=.42); SHE = mat("shadeglow", etex="jute.png", estr=1.0)
def sconce(x, y, s, z=2.23):
    bm = bmesh.new(); h, r = .40, .115
    addlathe(bm, [(r, -h / 2), (r, h / 2)], c=(0, 0, 0), seg=18, a0=-math.pi / 2, a1=math.pi / 2)
    l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops: lp[l].uv = ((math.atan2(lp.vert.co.y, lp.vert.co.x) + 1.6) * r / .42, lp.vert.co.z / .42)
    for v in bm.verts: v.co.x *= 1.0
    o = obj("sconce", bm, mat("shadeglow_s", etex="jute.png", estr=2.0), "EM", keepuv=True, loc=(x, y, z), rot=(0, 0, 0 if s > 0 else math.pi))
    bm = bmesh.new()
    for zz in (-h / 2, h / 2): addtube(bm, [(math.cos(a) * r, math.sin(a) * r, zz) for a in [-math.pi / 2 + math.pi * i / 14 for i in range(15)]], .007, 5)
    obj("sconcerim", bm, M["woodo"], "VC", loc=(x, y, z), rot=(0, 0, 0 if s > 0 else math.pi))
    light('POINT', (x + s * .055, y, z), SC_E, warm, .03, name="sconceL");
SC_E = 13
for y in (.02, 3.57, 6.75): sconce(WL, y, 1)
for y in (1.62, 6.80, -2.02): sconce(WR, y, -1)
def pendant(x, y):
    for r, z0, z1, mn, es in ((.155, 2.29, 2.56, "shadeglow_p", 1.5), (.225, 2.02, 2.31, "shadeglow_p", 1.5), (.145, 1.90, 2.03, "shadecane", 1.6)):
        bm = bmesh.new(); addlathe(bm, [(r, z0), (r, z1)], c=(x, y, 0), seg=36); l = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for lp in f.loops: a = lp[l].uv.x; lp[l].uv = (a * round(2 * math.pi * r / .42) * 1.0, lp.vert.co.z / .42)
        obj("pend", bm, mat(mn, etex="jute.png" if mn != "shadecane" else "cane.png", estr=es), "EM", keepuv=True)
        bm = bmesh.new()
        for z in (z0, z1): addtube(bm, [(x + math.cos(a) * r, y + math.sin(a) * r, z) for a in [2 * math.pi * i / 36 for i in range(36)]], .008, 5, closed=True)
        obj("pendrim", bm, M["woodd"], "VC")
    bm = bmesh.new(); addlathe(bm, [(.15, 1.915), (0, 1.915)], c=(x, y, 0), seg=24); addlathe(bm, [(.15, 2.31), (.222, 2.31)], c=(x, y, 0), seg=24); addlathe(bm, [(.222, 2.03), (.145, 2.03)], c=(x, y, 0), seg=24); obj("penddiff", bm, mat("lampdiff", emit=(1, .72, .40), estr=5), "EM")
    bm = bmesh.new(); addrod(bm, (x, y, 2.5), (x, y, CEIL), .004, 6); obj("cord", bm, M["black"], "VC")
    light('POINT', (x, y, 1.87), 16, warm, .10, name="pendDown"); light('POINT', (x, y, 2.63), 9, warm, .06, name="pendUp")
pendant(-.76, 5.45); pendant(.52, 5.45)
# cool fridge light spilling on the floor, track spots, shelf strip, menu board, heater
cool = kelvin(8200)
light('AREA', (.53, CY - .02, .90), 30, cool, rot=(d(90), 0, 0), sx=.72, sy=.60, size=.7, name="fridge")
light('AREA', (.53, CY + .33, CT + .10), 6, cool, rot=(d(180), 0, 0), sx=.6, sy=.4, size=.6, name="fridgetop")
for x in (-.75, -.1, .5, 1.1): light('SPOT', (x, 6.3, CEIL - .22), 85, kelvin(4600), .03, rot=(d(10 if x < 0 else -14), 0, 0), spot=d(85), blend=.7, name="track")
light('AREA', (-.96, CYF + .1, CZ1 - .04), 5, kelvin(3300), rot=(0, 0, 0), sx=.7, sy=.1, size=.7, name="shelf")
light('AREA', (-1.02, CY + .12, ZT + .22), 2.2, kelvin(8500), rot=(d(90), 0, 0), sx=.24, sy=.36, size=.3, name="menuL")
light("POINT", (WL + .24, 6.95, .15), 1.4, (.05, .12, 1), .06, name="heaterL")
light('AREA', (-.2, 2.6, CEIL - .03), 3.5, kelvin(3600), sx=2.4, sy=3.4, size=2, name="fill_mid"); light('AREA', (-.1, -1.2, CEIL - .03), 1.5, kelvin(3000), sx=2.4, sy=2.6, size=2, name="fill_front")
light('AREA', (0, 6.7, CEIL - .04), 8, kelvin(5000), sx=2.4, sy=1.4, size=2, name="fill_bar")

# =========================================================== GREEN FRONT FRAME + DOOR
def bars(name, rects, g="VC", zone="in", dy=.07, y=YF - .09):
    bm = bmesh.new()
    for x0, x1, z0, z1 in rects: addbox(bm, ((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, dy, z1 - z0))
    return obj(name, bm, M["green"], g, zone)
MX1, MX2 = -.42, .666; t = .05
bars("frame", [(FL, FL + t, 0, FT), (FR - t, FR, 0, FT), (FL, FR, FT - t, FT), (FL, FR, TR_, TR_ + t), (MX1 - .11, MX1, 0, FT), (MX2, MX2 + .07, 0, FT), (FL, MX1, 0, .06), (MX2, FR, 0, .06)] + [(x - .012, x + .012, TR_, FT) for x in (FL + .34, FL + .95, MX1 + .28, MX2 - .25, MX2 + .35, FR - .3)])
def arc(bm, cx, cz, r, a0, a1, rr=.014, y=YF - .075, n=16): addtube(bm, [(cx + math.cos(a) * r, y, cz + math.sin(a) * r) for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]], rr, 6)
bm = bmesh.new()   # fixed-pane arches
for r, leg in ((.50, .06), (.33, .06)): arc(bm, MX2 + .07, 1.16, r, 0, math.pi / 2); addtube(bm, [(MX2 + .07 + r, YF - .075, leg), (MX2 + .07 + r, YF - .075, 1.16)], .014, 6)
for r in (.62, .42): arc(bm, FL + .56, 1.62 - r + (.0 if r > .5 else -.22), r, 0, math.pi / 2); addtube(bm, [(FL + .05, YF - .075, 1.62 - (0 if r > .5 else .22)), (FL + .56, YF - .075, 1.62 - (0 if r > .5 else .22))], .014, 6); addtube(bm, [(FL + .56 + r, YF - .075, .06), (FL + .56 + r, YF - .075, 1.62 - r - (0 if r > .5 else .22))], .014, 6)
obj("arches", bm, M["green"], "VC")
gl = mat("glass")
for a, b, z0, z1 in ((FL + t, MX1 - .11, .06, TR_), (MX2 + .07, FR - t, .06, TR_), (FL + t, MX1 - .11, TR_ + t, FT - t), (MX1, MX2, TR_ + t, FT - t), (MX2 + .07, FR - t, TR_ + t, FT - t)): quad("pane", [(a, YF - .09, z0), (b, YF - .09, z0), (b, YF - .09, z1), (a, YF - .09, z1)], gl, "GL", uv=None)
# door leaf: origin at hinge (MX1)
bm = bmesh.new(); DW = MX2 - MX1 - .012; DH = TR_ - .012
for x0, x1, z0, z1 in ((0, .075, .012, DH), (DW - .085, DW, .012, DH), (0, DW, DH - .07, DH), (0, DW, .012, .10)): addbox(bm, ((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, .05, z1 - z0))
for r, top in ((.56, 1.86), (.38, 1.62)):
    cx = DW - .04; arc(bm, cx, top - r, r, math.pi / 2, math.pi, y=-.02); addtube(bm, [(cx - r, -.02, .10), (cx - r, -.02, top - r)], .014, 6)
for yy in (-.06, .06): addtube(bm, [(DW - .18, yy, .55), (DW - .18, yy, 1.30), (DW - .165, yy, 1.35), (DW - .13, yy, 1.37), (DW - .05, yy, 1.37), (DW - .04, 0, 1.37)], .016, 8); addtube(bm, [(DW - .18, yy, .55), (DW - .04, 0, .55)], .012, 6)
addbox(bm, (.25, -.03, DH - .02), (.28, .03, .05), mi=1)
obj("door", bm, [M["green"], M["black"]], "DOOR", loc=(MX1 + .006, YF - .09, 0))
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((.075, 0, .10), (DW - .085, 0, .10), (DW - .085, 0, DH - .07), (.075, 0, DH - .07))]; f = bm.faces.new(vs); l = bm.loops.layers.uv.new("UVMap")
for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[l].uv = c
obj("doorglass", bm, mat("fluted", (.85, .87, .86), .25, alpha=.45), "DOORGL", loc=(MX1 + .006, YF - .09, 0), keepuv=True)
COL += [["box", WL - .3, MX1 + .02, YF - .18, YF + .02], ["box", MX2 - .02, WR + .3, YF - .18, YF + .02]]

# =========================================================== EXTERIOR
TL, TRX, TY = -2.30, 2.12, -5.90
def tz(name, x0, x1, y0, y1, z0, z1, m, **k): return box(name, x0, x1, y0, y1, z0, z1, m, "LM", "out", **k)
def tiled(name, x0, x1, y, z0, z1, seed):      # riser with alternating slate / patterned tiles
    r = random.Random(seed); bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); x = x0; h = z1 - z0
    while x < x1 - .01:
        pat = r.random() < .38; w = min(.2 if pat else r.choice((.2, .4)), x1 - x)
        f = bm.faces.new([bm.verts.new(p) for p in ((x + .002, y, z0), (x + w - .002, y, z0), (x + w - .002, y, z1), (x + .002, y, z1))]); f.material_index = 4 if pat else r.randrange(4); s = .2 if pat else .4
        for lp, c in zip(f.loops, ((0, 0), (w, 0), (w, h), (0, h))): lp[l].uv = (c[0] / s, c[1] / s)
        x += w
    obj(name, bm, [M[f"slate{i}"] for i in range(4)] + [M["pattern"]], "LM", "out", keepuv=True)
def slabtop(name, x0, x1, y0, y1, z):
    bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); s = .6; nx = math.ceil((x1 - x0) / s); ny = math.ceil((y1 - y0) / s)
    for i in range(nx):
        for j in range(ny):
            a, b, c, e = x0 + i * s, min(x0 + i * s + s, x1), y0 + j * s, min(y0 + j * s + s, y1)
            f = bm.faces.new([bm.verts.new(p) for p in ((a + .002, c + .002, z), (b - .002, c + .002, z), (b - .002, e - .002, z), (a + .002, e - .002, z))]); f.material_index = R.randrange(4)
            for lp, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[l].uv = q
    obj(name, bm, [M[f"slate{i}"] for i in range(4)], "LM", "out", keepuv=True)
slabtop("terrace", TL, TRX, TY, YF - .16, TZ)
quad("threshold", [(MX1 - .1, YF - .5, -.0), (FR + .3, YF - .5, 0), (FR + .3, YF, 0), (MX1 - .1, YF, 0)][0:4], M["slate0"], "LM", "out", uv=None)
quad("threshold2", [(TL, YF - .5, 0), (MX1 - .1, YF - .5, 0), (MX1 - .1, YF, 0), (TL, YF, 0)], M["slate1"], "LM", "out", uv=None)
tiled("dr1", TL, TRX, YF - .5, -.2, 0, 3); slabtop("dt1", TL, TRX, YF - .82, YF - .5, -.2); tiled("dr2", TL, TRX, YF - .82, TZ, -.2, 4)
tiled("r1", TL, TRX, TY, TZ - .16, TZ, 5); slabtop("t1", TL - .1, TRX + .1, TY - .33, TY, TZ - .16); tiled("r2", TL - .1, TRX + .1, TY - .33, PZ, TZ - .16, 6)
quad("pave", [(-9, -8.0, PZ), (9, -8.0, PZ), (9, TY - .33, PZ), (-9, TY - .33, PZ)], M["concrete"], "LM", "out", uv=None)
quad("paveL", [(-9, TY - .33, PZ), (TL - .1, TY - .33, PZ), (TL - .1, YF - .5, PZ), (-9, YF - .5, PZ)], M["concrete"], "LM", "out", uv=None)
quad("kerb", [(-9, -8.0, RZ), (9, -8.0, RZ), (9, -8.0, PZ), (-9, -8.0, PZ)], M["concrete"], "LM", "out", uv=None)
quad("road", [(-14, -19, RZ), (14, -19, RZ), (14, -8, RZ), (-14, -8, RZ)], M["asphalt"], "LM", "out", uv=None)
# brick wall on the right of the terrace, sloping down to the street
bm = bmesh.new(); bx0, bx1 = TRX, TRX + .26; prof = [(YF - .16, 3.15), (-3.9, 3.1), (-4.9, 2.55), (-5.75, 2.25), (-6.0, 2.2)]
for x, fl in ((bx0, 1), (bx1, 0)):
    vs = [bm.verts.new((x, y, z)) for y, z in prof] + [bm.verts.new((x, -6.0, PZ)), bm.verts.new((x, YF - .16, PZ))]; f = bm.faces.new(vs if fl else vs[::-1])
for a, b in zip(prof, prof[1:]): bm.faces.new([bm.verts.new(p) for p in ((bx0, a[0], a[1]), (bx0, b[0], b[1]), (bx1, b[0], b[1]), (bx1, a[0], a[1]))])
bm.faces.new([bm.verts.new(p) for p in ((bx0, -6.0, PZ), (bx1, -6.0, PZ), (bx1, -6.0, 2.2), (bx0, -6.0, 2.2))])
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); obj("brickwall", bm, M["brick"], "LM", "out")
bm = bmesh.new()      # pillar with jali blocks and toothed bricks
for i in range(26):
    z = PZ + .115 * i; off = .04 if i % 3 == 0 else 0; addbox(bm, (bx0 + .13 + R.uniform(-.004, .004), -6.06 + off * .3, z + .055), (.30 + off, .16, .105), mi=0)
for z in (.95, 1.45, 2.0, -.1):
    addbox(bm, (bx0 + .18, -6.15, z), (.20, .03, .20), mi=0)
    for i in range(3):
        for j in range(3): addbox(bm, (bx0 + .12 + i * .06, -6.163, z - .06 + j * .06), (.036, .012, .036), mi=1)
obj("pillar", bm, [M["brick"], M["black"]], "VC", "out")
for i in range(5): box("tooth", bx0 - .10, bx0, -3.9 - i * .42, -3.78 - i * .42, 2.78 - .13 * i, 2.87 - .13 * i, M["brick"], "VC", "out")
COL += [["box", bx0 - .04, bx1 + .1, -6.15, YF], ["box", -2.62, -2.30, -6.1, YF]]
quad("whitew", [(bx1, -6.0, PZ), (4.6, -6.0, PZ), (4.6, -6.0, 1.95), (bx1, -6.0, 1.95)], M["whitewall"], "LM", "out", uv=None); box("whitewt", bx1, 4.6, -6.0, -5.8, 1.95, 2.02, M["whitewall"], "LM", "out")
# left boundary wall of the terrace
box("lwall", TL - .12, TL, -5.75, YF - .16, PZ, .35, M["concrete"], "LM", "out")
# sign board + light box
box("signboard", -2.0, 1.86, -3.72, -3.62, 3.28, 4.38, M["white"], "LM", "out"); box("lbox", -1.40, 1.28, -3.86, -3.72, 3.42, 4.22, M["white"], "VC", "out")
quad("lboxf", [(-1.40, -3.865, 3.42), (1.28, -3.865, 3.42), (1.28, -3.865, 4.22), (-1.40, -3.865, 4.22)], mat("signbox", etex="sign_box.png", estr=2.6), "EM", "out")
box("vsign", 2.28, 2.56, -6.32, -6.14, 1.72, 3.10, M["white"], "VC", "out")
quad("vs1", [(2.28, -6.325, 1.74), (2.56, -6.325, 1.74), (2.56, -6.325, 3.08), (2.28, -6.325, 3.08)], mat("vsign1", etex="sign_v1.png", estr=3), "EM", "out")
quad("vs2", [(2.275, -6.14, 1.74), (2.275, -6.32, 1.74), (2.275, -6.32, 3.08), (2.275, -6.14, 3.08)], mat("vsign2", etex="sign_v2.png", estr=3), "EM", "out")
# awning
bm = bmesh.new(); n = 24; AX0, AX1 = -2.28, 2.14; yb, yf, zb, zf = -3.35, -5.45, 3.12, 2.66; ro = []
for j in range(7):
    t_ = j / 6; ro.append([bm.verts.new((AX0 + (AX1 - AX0) * i / n, yb + (yf - yb) * t_, zb + (zf - zb) * t_ - .05 * math.sin(math.pi * t_) * (1 + .3 * math.sin(i * 1.3)))) for i in range(n + 1)])
for a, b in zip(ro, ro[1:]):
    for i in range(n): f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); f.smooth = True
val = []
for k in range(3): val.append([bm.verts.new((AX0 + (AX1 - AX0) * i / (n * 4), yf - .01 + .01 * math.sin(i * .8) * k, zf - .30 * k / 2 + (.025 * abs(math.sin(i * math.pi / 4)) if k == 2 else 0))) for i in range(n * 4 + 1)])
for a, b in zip(val, val[1:]):
    for i in range(n * 4): f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); f.smooth = True
o = obj("awning", bm, M["awning"], "VC", "out")
bm = bmesh.new()
for x in (AX0 + .5, AX1 - .5): addtube(bm, [(x, yb, 2.95), (x - .3, (yb + yf) / 2, 2.85), (x, yf, 2.70)], .022, 6)
addrod(bm, (AX0, yf, zf), (AX1, yf, zf), .03, 8); obj("awnarm", bm, M["white"], "VC", "out")
# fascia under the awning (green shutter housing)
box("fascia", -2.2, 2.1, YF - .34, YF - .16, 2.66, 3.05, M["green"], "LM", "out")
for x in (-2.0, 1.75): box("jamb", x - .06 if x < 0 else x, x + .06 if x < 0 else x + .12, YF - .24, YF - .16, 0, 2.66, M["green"], "VC", "out")
# neon (traced from the rendered lettering)
def neon():
    nj = json.load(open(HERE + "/neon.json")); w, h, cs = nj["w"], nj["h"], nj["c"]
    S = 1.05 / w; cu = bpy.data.curves.new("neonc", 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .018
    for c in cs:
        if len(c) < 4: continue
        sp = cu.splines.new('POLY'); sp.points.add(len(c) - 1); sp.use_cyclic_u = True
        for p, (x, y) in zip(sp.points, c): p.co = ((x - w / 2) * S, (h / 2 - y) * S, 0, 1)
    o = bpy.data.objects.new("neonc", cu); sc.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return me
me = neon()
for nm, off, m_, g, s in (("neonface", .075, mat("neonblack", (.03, .025, .02), .4), "VC", 1.0), ("neonglow", .045, mat("neonglow", emit=(1, .62, .18), estr=14), "EM", 1.045)):
    o = bpy.data.objects.new(nm, me.copy()); sc.collection.objects.link(o); o.data.materials.clear(); o.data.materials.append(m_); o["g"] = g; o["zone"] = "out"
    o.matrix_world = Matrix.Translation((bx0 - off, -5.0, 1.95)) @ Euler((math.pi / 2, 0, -math.pi / 2)).to_matrix().to_4x4() @ Matrix.Scale(s, 4); boxuv(o)
for yy in (-4.6, -4.87, -5.13, -5.4): light('POINT', (bx0 - .06, yy, 1.95), 2.4, (1, .55, .16), .07, name="neonL")
# terrace props : A-board, palm, bin, mop bucket, pink shelf with plants, bar stool tables
bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); Mx = Matrix.Translation((1.02, YF - .30, 0)) @ Euler((d(-12), 0, d(8))).to_matrix().to_4x4()
bd = [(-.24, 0), (-.12, 0), (-.11, .07), (-.05, .12), (.05, .12), (.11, .07), (.12, 0), (.24, 0), (.24, .80), (-.24, .80)]
f = bm.faces.new([bm.verts.new(Mx @ Vector((x, 0, z))) for x, z in bd]);
for lp, (x, z) in zip(f.loops, bd): lp[l].uv = ((x + .24) / .48, z / .80)
obj("aboard", bm, mat("mirror", (.75, .78, .80), .08, 1), "GL", "out", keepuv=True)
bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new(Mx @ Vector(p)) for p in ((-.24, -.003, 0), (.24, -.003, 0), (.24, -.003, .80), (-.24, -.003, .80))])
for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[l].uv = c
obj("aboardtxt", bm, mat("aboardtxt", rough=.5, tex="aboard.png", clip=True), "GL", "out", keepuv=True)
put("palm", 1.72, -3.95, 0, .28, -.0 + TZ + .0, "out"); put("palm", 1.35, -3.62, 120, .22, -.2, "out")
put("fiddle", -1.55, -3.62, 30, 0, 0, "out"); put("pothos", -.95, -4.15, 10, .24, TZ, "out"); put("pothos", -1.45, -4.2, 120, .24, TZ, "out"); put("fiddle2", -1.95, -4.1, 200, .22, TZ, "out"); put("pothos", -1.95, -4.7, 60, .2, TZ, "out")
bm = bmesh.new(); bx, by = 1.82, -5.35; addbox(bm, (bx, by, TZ + .38), (.42, .46, .76), taper=.82); addbox(bm, (bx, by, TZ + .79), (.46, .50, .06)); n0 = len(bm.verts); addlathe(bm, [(.23, -.25), (.23, .25)], c=(0, 0, 0), seg=14, a0=0, a1=math.pi)
bm.verts.ensure_lookup_table()
for v in bm.verts[n0:]: v.co = Vector((bx + v.co.x, by + v.co.z, TZ + .82 + v.co.y * .8))
obj("bin2", bm, M["binm"], "VC", "out"); COL.append(["cyl", bx, by, .28])
bm = bmesh.new(); addrod(bm, (2.02, -5.62, TZ + .05), (2.06, -5.8, TZ + 1.25), .011, 8, mi=1); addlathe(bm, [(.12, 0), (.10, .04), (.03, .07)], c=(2.0, -5.60, TZ), seg=16, mi=2)
addlathe(bm, [(.17, 0), (.22, .22), (.23, .22), (.2, .05)], c=(1.95, -6.05, TZ - .16), seg=20, mi=0, capb=True); addlathe(bm, [(.12, 0), (.15, .28), (.16, .28), (.14, .05)], c=(2.32, -6.45, PZ), seg=18, mi=3, capb=True); obj("mop", bm, [M["blue"], M["steel"], M["paper"], mat("gbucket", (.05, .06, .12), .5)], "VC", "out")
bm = bmesh.new()
for z in (TZ + .42, TZ + 1.0, TZ + 1.5): addbox(bm, (-2.05, -5.15, z), (.36, .55, .02))
for x in (-2.23, -1.87):
    for y in (-5.42, -4.88): addrod(bm, (x, y, TZ), (x, y, TZ + 1.75), .012, 6)
    addtube(bm, [(x, -5.15 + .27 * math.cos(a), TZ + 1.75 + .27 * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]], .012, 6)
addbox(bm, (-2.05, -5.15, TZ + .2), (.38, .5, .4), mi=0); addbox(bm, (-2.05, -5.15, TZ + 1.62), (.34, .5, .24), mi=1); obj("pinkshelf", bm, [M["pinkm"], M["brick"]], "VC", "out"); COL.append(["box", -2.3, -1.8, -5.5, -4.8])
put("drac2", -2.05, -5.15, 0, 0, TZ + .43, "out"); put("drac2", -2.05, -5.15, 80, 0, TZ + 1.0, "out")
# high table + stools on the terrace
bm = bmesh.new(); addlathe(bm, [(0, 1.0), (.24, 1.0), (.25, 1.012), (.24, 1.024), (0, 1.024)], c=(-1.1, -5.0, TZ), seg=28, mi=0); addrod(bm, (-1.1, -5.0, TZ), (-1.1, -5.0, TZ + 1.0), .025, 10, mi=1); addlathe(bm, [(.2, 0), (.2, .02), (.04, .04)], c=(-1.1, -5.0, TZ), seg=20, mi=1)
for x, y in ((-.55, -4.55),):
    for sx in (-1, 1):
        for sy in (-1, 1): addrod(bm, (x + sx * .22, y + sy * .2, TZ), (x + sx * .18, y + sy * .16, TZ + .74), .013, 6, mi=1)
    addbox(bm, (x, y, TZ + .74), (.38, .34, .03), mi=2); addtube(bm, [(x + math.cos(a) * .2, y + math.sin(a) * .18, TZ + .98) for a in [math.pi * i / 12 for i in range(13)]], .014, 6, mi=2)
    for sg in (0, math.pi): addrod(bm, (x + math.cos(sg) * .19, y, TZ + .74), (x + math.cos(sg) * .2, y, TZ + .98), .012, 6, mi=1)
obj("hightable", bm, [M["marble"], M["bronze"], M["rope"]], "VC", "out"); COL += [["cyl", -1.1, -5.0, .26], ["cyl", -.55, -4.55, .26]]
# rubble + scooter-free kerb weeds
bm = bmesh.new()
for i in range(60): s = R.uniform(.01, .045); addbox(bm, (R.uniform(1.6, 4.2), R.uniform(-7.4, -6.35), PZ + s * .3), (s, s * 1.3, s * .7), rot=(R.random(), R.random(), R.random() * 3))
for i in range(40): s = R.uniform(.006, .02); addbox(bm, (R.uniform(-6, 6), R.uniform(-8.0, -6.5), PZ + s * .3), (s, s * 1.3, s * .6), rot=(R.random(), R.random(), R.random() * 3))
obj("rubble", bm, M["concrete"], "VC", "out")
bm = bmesh.new()
for i in range(70): x, y = R.gauss(2.75, .25), R.gauss(-6.25, .1); F.leafmesh(bm, (x, y, PZ), (R.uniform(-.5, .5), R.uniform(-.6, .2), 1), R.uniform(.1, .24), .018, .5, 0, 0, False, 3)
obj("weeds", bm, M["leaf2"], "VC", "out")

# ---- camera-projected photo facade (pose solved from IMG_7942)
pose = np.load(HERE + "/pnp.npy")
from mathutils import Euler as E3
import itertools
def rotm(p):
    a, b, c = p[3:6]; rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return rz @ ry @ rx
RM = rotm(pose)
def puv(P_): q = RM @ (np.array(P_) - pose[:3]); return ((868 * q[0] / q[1] + 450) / 900, 1 - (600 - 868 * q[2] / q[1]) / 1200)
FAC = mat("facade", etex="facade.png", estr=1.0)
def proj_grid(name, f, nu, nv, u0, u1, v0, v1):
    bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); g = [[bm.verts.new(f(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            fc = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for lp in fc.loops: lp[l].uv = puv(lp.vert.co)
    return obj(name, bm, FAC, "EM", "out", keepuv=True)
def xz(y): return lambda a, b: (a, y, b)
proj_grid("fac_upper", xz(-3.60), 24, 16, -6.2, 2.45, 3.05, 8.75)           # upper storeys
proj_grid("fac_left", xz(-3.95), 12, 10, -6.0, -2.30, -.72, 3.4)            # neighbouring shutter
proj_grid("fac_right", xz(-5.2), 12, 16, 2.40, 6.0, 1.9, 9.6)               # building on the right
proj_grid("fac_right2", xz(-5.6), 4, 6, 4.6, 6.2, -.72, 2.2)
# surroundings the photo does not reach : dark neighbours, opposite side, trees
DK = mat("darkbld", (.10, .095, .09), .95)
for i, (x0, x1, y0, y1, z) in enumerate(((-16, -6.0, -4.6, -2, 6.5), (6.0, 16, -5.4, -2, 8), (-16, -9, -30, -19, 5), (-8, -2, -30, -20, 3.2), (0, 7, -30, -20, 6), (8, 16, -30, -19, 4.4))): box(f"dk{i}", x0, x1, y0, y1, RZ, z, DK, "LM", "out")
quad("road2", [(-14, -24, RZ), (14, -24, RZ), (14, -19, RZ), (-14, -19, RZ)], M["concrete"], "LM", "out", uv=None)
r = random.Random(3); bm = bmesh.new()
for tx, ty in ((-6.5, -19.6), (-1.5, -20.2), (3.6, -19.4), (8.5, -20)):
    addrod(bm, (tx, ty, RZ), (tx + .2, ty, 2.4), .16, 8, r2=.10, mi=0)
    for i in range(420): a, e, rr = r.uniform(0, 6.28), r.uniform(-.6, 1.2), r.uniform(.5, 1.9); F.leafmesh(bm, (tx + math.cos(a) * math.cos(e) * rr, ty + math.sin(a) * math.cos(e) * rr, 3.1 + math.sin(e) * rr), (r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.8, .4)), .42, .24, .3, 1, 0, False, 2)
obj("trees", bm, [M["stem"], M["leaf"]], "VC", "out")
bm = bmesh.new()      # overhead cables + street-lamp pole
for z, yy, sag in ((3.75, -6.4, .35), (3.82, -6.5, .4), (5.6, -6.8, .5), (6.4, -7.0, .4), (6.1, -7.2, .6)): addtube(bm, [(-14 + 28 * i / 24, yy, z - sag * (1 - ((i - 12) / 12) ** 2)) for i in range(25)], .014, 5)
addrod(bm, (6.8, -8.4, RZ), (6.8, -8.4, 6.2), .07, 10); addrod(bm, (6.8, -8.4, 6.2), (5.9, -9.2, 6.4), .04, 8); addrod(bm, (-8.5, -18.8, RZ), (-8.5, -18.8, 6.2), .07, 10); addrod(bm, (-8.5, -18.8, 6.2), (-7.4, -18, 6.5), .04, 8); obj("cables", bm, M["black"], "VC", "out")
bm = bmesh.new(); addbox(bm, (5.8, -9.3, 6.38), (.28, .5, .06)); addbox(bm, (-7.3, -17.9, 6.48), (.28, .5, .06)); obj("lampheads", bm, mat("streetglow", emit=(1, .72, .38), estr=22), "EM", "out")
light('AREA', (-.06, -3.95, 3.82), 110, kelvin(3400), rot=(d(90), 0, 0), sx=2.6, sy=.78, size=2, name="signL"); light('AREA', (-.06, -3.95, 3.40), 26, kelvin(3400), rot=(d(20), 0, 0), sx=2.6, sy=.2, size=2, name="signDn")
light('AREA', (2.42, -6.36, 2.4), 60, kelvin(3600), rot=(d(90), 0, 0), sx=.26, sy=1.3, size=1, name="vsignL"); light('AREA', (2.22, -6.23, 2.4), 14, kelvin(3600), rot=(d(90), 0, d(-90)), sx=.16, sy=1.3, size=1, name="vsignL2")
light('POINT', (3.0, -6.6, 2.2), 9, kelvin(3400), .2, name="wallwash")
light('SPOT', (5.8, -9.3, 6.3), 380, kelvin(2500), .25, rot=(0, d(6), 0), spot=d(130), blend=.8, name="street1"); light('SPOT', (-7.3, -17.9, 6.4), 450, kelvin(2700), .25, rot=(0, 0, 0), spot=d(130), blend=.8, name="street2")
light('SPOT', (-2.2, -13.6, 4.6), 110, kelvin(3000), .5, rot=(d(42), 0, d(-8)), spot=d(75), blend=.9, name="streetfill")
light('POINT', (-.1, -4.3, 2.5), 10, kelvin(2900), .25, name="porch")
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.012, .016, .028, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
# global exposure balance (tuned against the photos)
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.data.energy *= (3.0 if o.location.y > YF else 2.2)
# hide prototypes
for o in list(bpy.data.objects):
    if o.name.startswith("P_"): bpy.data.objects.remove(o)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get("g") in ("GL", "DOORGL"): o.visible_shadow = False
    if o.type == 'MESH' and o.get("g") == "EM" and "fac_" not in o.name and "pend" not in o.name and "sconce" not in o.name: o.visible_shadow = False
json.dump(dict(col=COL, door=dict(x=MX1 + .006, y=YF - .09, w=DW), floor=dict(terrace=TZ, pave=PZ, road=RZ, YF=YF, TY=TY)), open(HERE + "/layout.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=HERE + "/district.blend")
print("OBJECTS", len(bpy.data.objects), "TRIS", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
