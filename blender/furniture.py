from lib import *

def materials():
    M = dict(
        plaster=mat("plaster", rough=.88, tex="plaster.png", nrm="plaster_n.png", uv=1.9, nstr=.35, tint=(.80, .76, .70)),
        ceiling=mat("ceiling", rough=.9, tex="plaster.png", nrm="plaster_n.png", uv=2.4, nstr=.3, tint=(.82, .79, .74)),
        bench=mat("bench", rough=.8, tex="plaster.png", nrm="plaster_n.png", uv=1.2, nstr=.3, tint=(.66, .66, .62)),
        grout=mat("grout", (.06, .06, .06), .9),
        pattern=mat("pattern", rough=.42, tex="pattern.png", uv=.2),
        terracotta=mat("terracotta", rough=.6, tex="terracotta.png", nrm="terracotta_n.png", uv=.6, nstr=.6),
        wood=mat("wood", rough=.42, tex="wood.png", nrm="wood_n.png", uv=.75, nstr=.25),
        woodd=mat("woodd", rough=.45, tex="wood.png", nrm="wood_n.png", uv=.6, nstr=.25, tint=(.62, .55, .5)),
        woodo=mat("woodo", rough=.5, tex="wood.png", uv=.5, tint=(1.5, 1.45, 1.2)),
        marble=mat("marble", rough=.22, tex="marble.png", uv=.8),
        cane=mat("cane", rough=.65, tex="cane.png", uv=.12, clip=True),
        rattan=mat("rattan", rough=.7, tex="rattan.png", uv=.3),
        black=mat("black", (.012, .012, .012), .42), blackgl=mat("blackgl", (.008, .008, .009), .12),
        leather=mat("leather", (.30, .105, .045), .4, nrm="leather_n.png", uv=.22, nstr=.35),
        cream=mat("cream", (.50, .42, .31), .42, nrm="leather_n.png", uv=.2, nstr=.3),
        seat=mat("seat", (.46, .40, .32), .85, nrm="fabric_n.png", uv=.12, nstr=.6),
        olive=mat("olive", (.085, .09, .03), .85, nrm="fabric_n.png", uv=.12, nstr=.8),
        rope=mat("rope", (.30, .23, .15), .85, nrm="rope_n.png", uv=.1, nstr=.9), ropel=mat("ropel", (.44, .38, .30), .85, nrm="rope_n.png", uv=.09, nstr=.9),
        bronze=mat("bronze", (.055, .045, .038), .45, .5), brass=mat("brass", (.55, .40, .17), .32, 1),
        green=mat("green", (.062, .098, .055), .42), greyp=mat("greyp", (.33, .33, .32), .6), white=mat("white", (.80, .79, .76), .45), steel=mat("steel", (.6, .6, .6), .25, 1),
        kitkat=mat("kitkat", rough=.3, tex="kitkat.png", nrm="kitkat_n.png", rtex="kitkat_r.png", uv=1.2, nstr=.8),
        top=mat("top", (.14, .105, .09), .35), splash=mat("splash", (.052, .066, .062), .5),
        brick=mat("brick", rough=.85, tex="brick.png", nrm="brick_n.png", uv=1.05, nstr=.9),
        asphalt=mat("asphalt", rough=.9, tex="asphalt.png", nrm="asphalt_n.png", uv=2.0, nstr=.9), concrete=mat("concrete", rough=.9, tex="concrete.png", nrm="concrete_n.png", uv=2.2, nstr=.8),
        whitewall=mat("whitewall", rough=.9, tex="plaster.png", nrm="plaster_n.png", uv=1.6, nstr=.4, tint=(.78, .78, .8)),
        leaf=mat("leaf", (.035, .085, .022), .42), leaf2=mat("leaf2", (.055, .13, .03), .45), leaf3=mat("leaf3", (.10, .14, .05), .55), soil=mat("soil", (.06, .04, .025), .95), pot=mat("pot", (.02, .02, .02), .5), stem=mat("stem", (.10, .06, .035), .8),
        binm=mat("bin", (.012, .065, .025), .42), glassy=mat("plastic", (.75, .78, .8), .15), awning=mat("awning", (.085, .085, .06), .85, nrm="fabric_n.png", uv=.1, nstr=.5), blue=mat("blue", (.02, .05, .30), .4), red=mat("red", (.35, .02, .03), .6), pinkm=mat("pinkmetal", (.16, .03, .05), .5),
        bread=mat("bread", (.50, .24, .07), .6), paper=mat("paper", (.75, .70, .62), .9), kraft=mat("kraft", (.45, .30, .17), .9), skin=mat("cup", (.62, .58, .52), .3))
    for i in range(4): M[f"slate{i}"] = mat(f"slate{i}", rough=.40, tex=f"slate{i}.png", nrm="slate_n.png", uv=.4, nstr=.30)
    return M

# ---------------------------------------------------------------- furniture prototypes (facing +y, origin on the floor)
def black_chair(M):
    bm = bmesh.new(); w, d, r = .62, .62, .010; zt, zs, zb = .64, .40, .60
    for sx in (-1, 1):
        x = sx * w / 2
        addtube(bm, [(x, d / 2, 0), (x, d / 2, zt), ], r); addtube(bm, [(x, -d / 2, 0), (x, -d / 2, zt + .02)], r)
        addtube(bm, [(x, d / 2, zt), (x, -d / 2, zt)], r); addtube(bm, [(x, d / 2, zs), (x, -d / 2, zs)], r); addtube(bm, [(x, d / 2, .52 + .0), (x, -d / 2, .52)], r * .8)
        for i in range(1, 15):
            y = -d / 2 + d * i / 15; addrod(bm, (x, y, zs), (x, y, zt), .0055, 5, cap=False)
        addtube(bm, [(x, d / 2, .10), (x, -d / 2, .10)], r); addtube(bm, [(x, d / 2, .10), (x, 0, zs)], r * .8, 6); addtube(bm, [(x, -d / 2, .10), (x, 0, zs)], r * .8, 6)
    for z in (zs, .48, .56, zt): addtube(bm, [(-w / 2, -d / 2, z), (w / 2, -d / 2, z)], r)
    addtube(bm, [(-w / 2, d / 2, zs), (w / 2, d / 2, zs)], r); addtube(bm, [(-w / 2, 0, .10), (w / 2, 0, .10)], r * .8, 6)
    addtube(bm, [(-w / 2, -d / 2, .1), (w / 2, -d / 2, .1)], r)
    addcushion(bm, (0, .01, zs + .06), (w - .04, d - .03, .12), .3, 14, 14, mi=1, seed=3, wrinkle=.008)
    addcushion(bm, (0, -d / 2 + .13, zs + .31), (w - .06, .44, .20), 1, 18, 14, rot=(math.radians(68), 0, 0), mi=1, seed=8, wrinkle=.022)
    return obj("P_black", bm, [M["black"], M["cream"]], "VC")

def slat(bm, a, b, w, t, mi=0): addtube(bm, [a, b], 0, mi=mi, flat=(w, t))

def leather_lounge(M):
    bm = bmesh.new(); w, d = .64, .66
    for sx in (-1, 1):
        x = sx * w / 2
        addrod(bm, (x, d / 2, 0), (x, d / 2 - .03, .60), .018, 8, r2=.024); addrod(bm, (x, -d / 2 - .02, 0), (x, -d / 2 + .06, .56), .018, 8, r2=.024)
        pts = [(x, d / 2 + .03 - t * (d + .04), .60 + .02 * math.sin(t * 3.1) - t * .03) for t in [i / 8 for i in range(9)]]; addtube(bm, pts, 0, flat=(.052, .028))
        slat(bm, (x, d / 2 - .01, .36), (x, -d / 2 + .03, .32), .03, .05); slat(bm, (x, d / 2 - .01, .14), (x, -d / 2, .14), .022, .035)
        addtube(bm, [(x * .93, -d / 2 + .14, .34), (x * .93, -d / 2 - .16, .98)], 0, flat=(.035, .03))
    slat(bm, (-w / 2, d / 2 - .01, .35), (w / 2, d / 2 - .01, .35), .03, .055); slat(bm, (-w / 2, -d / 2 + .04, .32), (w / 2, -d / 2 + .04, .32), .03, .05)
    slat(bm, (-w / 2 * .93, -d / 2 - .16, .98), (w / 2 * .93, -d / 2 - .16, .98), .05, .035); slat(bm, (-w / 2 * .93, -d / 2 + .10, .44), (w / 2 * .93, -d / 2 + .10, .44), .035, .03)
    addcushion(bm, (0, .02, .40), (w - .05, d - .06, .10), .3, 18, 18, rot=(math.radians(4), 0, 0), mi=1, seed=12, wrinkle=.014)
    n = 16
    for i in range(n):                              # woven rope back
        x = -w * .43 + w * .86 * i / (n - 1); pts = []
        for k in range(15): t = k / 14; pts.append((x, -d / 2 + .11 - .26 * t + .008 * (1 if (i + k) % 2 else -1), .44 + .53 * t))
        addtube(bm, pts, .0085, 5, mi=2)
    for k in range(13):
        t = (k + .5) / 13; pts = [(-w * .44 + w * .88 * i / 16, -d / 2 + .11 - .26 * t + .008 * (-1 if (i + k) % 2 else 1), .44 + .53 * t) for i in range(17)]; addtube(bm, pts, .0075, 5, mi=2)
    return obj("P_leather", bm, [M["wood"], M["leather"], M["ropel"]], "VC")

def cane_lounge(M):
    bm = bmesh.new(); w, d = .66, .66
    for sx in (-1, 1):
        x = sx * w / 2
        addrod(bm, (x, d / 2, 0), (x, d / 2 - .06, .56), .017, 8, r2=.026); addrod(bm, (x, -d / 2, 0), (x, -d / 2 + .05, .54), .017, 8, r2=.026)
        pts = [(x, d / 2 - t * (d + .02), .575 - .035 * t) for t in [i / 6 for i in range(7)]]; addtube(bm, pts, 0, flat=(.07, .03))
        slat(bm, (x, d / 2 - .04, .30), (x, -d / 2 + .04, .27), .03, .05); slat(bm, (x * .94, -d / 2 + .10, .33), (x * .94, -d / 2 - .10, .86), .05, .03)
    l = bm.loops.layers.uv.verify()
    slat(bm, (-w / 2, d / 2 - .05, .31), (w / 2, d / 2 - .05, .31), .03, .06); slat(bm, (-w / 2, -d / 2 - .10, .86), (w / 2, -d / 2 - .10, .86), .04, .045); slat(bm, (-w / 2, -d / 2 + .08, .40), (w / 2, -d / 2 + .08, .40), .03, .04)
    addcushion(bm, (0, .02, .385), (w - .07, d - .04, .11), .25, 12, 12, mi=1, seed=4, wrinkle=.006)
    def panel(a, b, c, dd):
        f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, dd)]); f.material_index = 2
    for sx in (-1, 1): panel((sx * w / 2, d / 2 - .06, .33), (sx * w / 2, -d / 2 + .05, .30), (sx * w / 2, -d / 2 + .06, .53), (sx * w / 2, d / 2 - .07, .555))
    panel((-w * .45, -d / 2 + .085, .42), (w * .45, -d / 2 + .085, .42), (w * .45, -d / 2 - .085, .84), (-w * .45, -d / 2 - .085, .84))
    return obj("P_canelounge", bm, [M["wood"], M["seat"], M["cane"]], "VC")

def tub_chair(M):
    bm = bmesh.new(); r = .30
    ang = [math.radians(-200 + 220 * i / 18) for i in range(19)]           # rail open to the front (+y)
    addtube(bm, [(math.cos(a) * (r + .02), math.sin(a) * (r + .01), .715 - .05 * max(0, math.sin(a)) - .02 * (math.sin(a) > 0)) for a in ang], 0, flat=(.062, .03))
    arr = [math.radians(-170 + 160 * i / 14) for i in range(15)]; l = bm.loops.layers.uv.verify()
    for k, (z0, z1) in enumerate(((.47, .70),)):
        lo = [bm.verts.new((math.cos(a) * r * .97, math.sin(a) * r * .97, z0)) for a in arr]; hi = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, z1)) for a in arr]
        for i in range(14):
            f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i])); f.material_index = 2; f.smooth = True
            for lp, (u, v) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))): lp[l].uv = (u * .47, v * 1.9)
    for z in (.46, .40): addtube(bm, [(math.cos(a) * r * .98, math.sin(a) * r * .98, z) for a in arr], 0, flat=(.03, .045))
    for a in (20, 160): addrod(bm, (math.cos(math.radians(a)) * (r + .03), math.sin(math.radians(a)) * (r + .02), 0), (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, .66), .017, 8, r2=.026)
    for a in (-35, -145): addrod(bm, (math.cos(math.radians(a)) * (r + .05), math.sin(math.radians(a)) * (r + .05), 0), (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, .70), .017, 8, r2=.026)
    prof = [(.0, .40), (.27, .40), (.285, .43), (.28, .46), (.20, .478), (0, .482)]; addlathe(bm, prof, seg=24, mi=1); addlathe(bm, [(.295, .36), (.295, .405)], seg=24, mi=0)
    return obj("P_tub", bm, [M["wood"], M["seat"], M["cane"]], "VC", keepuv=False)

def rope_chair(M):
    bm = bmesh.new(); w, d = .60, .58
    def rail(z, k=1.0, n=22):
        o = []
        for i in range(n + 1):
            t = i / n; a = math.pi * t; x = -math.cos(a) * w / 2 * k; y = d * .42 - (math.sin(a) ** .55) * d * .92 * k
            o.append((x, y, z - .05 * abs(math.cos(a)) ** 3))
        return o
    addtube(bm, rail(.72), .017, 8, mi=1); addtube(bm, rail(.47, .97), .012, 6, mi=0)
    A, B = rail(.72, 1, 72), rail(.47, .97, 72)
    for i in range(1, 72): addtube(bm, [A[i], B[i]], .0065, 5, mi=1)
    for sx in (-1, 1):
        addrod(bm, (sx * (w / 2 + .01), d * .43, 0), (sx * w / 2, d * .42, .68), .014, 8, mi=0); addrod(bm, (sx * (w * .36), -d * .46, 0), (sx * w * .34, -d * .40, .47), .014, 8, mi=0)
        addtube(bm, [(sx * w / 2, d * .42, .42), (sx * w * .34, -d * .40, .42)], .011, 6, mi=0)
    addtube(bm, [(-w / 2, d * .42, .42), (w / 2, d * .42, .42)], .011, 6, mi=0)
    for i in range(13): x = -w * .44 + w * .88 * i / 12; addtube(bm, [(x, d * .41, .435), (x * .8, -d * .40, .435)], .008, 4, mi=1)
    for i in range(12): y = -d * .36 + d * .76 * i / 11; k = .40 + .06 * i / 11; addtube(bm, [(-w * k, y, .442), (w * k, y, .442)], .008, 4, mi=1)
    addcushion(bm, (0, -d * .30, .60), (.40, .34, .13), 1, 12, 10, rot=(math.radians(70), 0, 0), mi=2, seed=6, wrinkle=.014)
    return obj("P_rope", bm, [M["bronze"], M["rope"], M["olive"]], "VC")

def round_table(M, r=.33, h=.74, name="P_round"):
    bm = bmesh.new()
    addlathe(bm, [(0, h), (r - .012, h), (r, h - .008), (r, h - .016), (r - .01, h - .024), (0, h - .024)][::-1], seg=40, mi=0)
    addlathe(bm, [(.23, 0), (.23, .02), (.19, .035), (.06, .06), (.035, .09), (.035, .20), (.045, .22), (.038, .25), (.06, .36), (.05, .44), (.032, .52), (.05, .54), (.035, .58), (.035, h - .05), (.10, h - .03)], seg=20, mi=1)
    return obj(name, bm, [M["marble"], M["blackgl"]], "VC")

def wood_table(M, lx=.70, ly=1.25, h=.75):
    bm = bmesh.new(); n = 6                     # top is subdivided for baked light
    g = [[bm.verts.new((-lx / 2 + lx * i / n, -ly / 2 + ly * j / (2 * n), h)) for i in range(n + 1)] for j in range(2 * n + 1)]
    for j in range(2 * n):
        for i in range(n): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    addbox(bm, (0, 0, h - .0165), (lx, ly, .032))
    for sx in (-1, 1):
        for sy in (-1, 1):
            addtube(bm, [(sx * (lx / 2 - .10), sy * (ly / 2 - .10), h - .03), (sx * (lx / 2 - .04), sy * (ly / 2 - .02), 0)], 0, flat=(.052, .052))
    return obj("P_wtable", bm, M["wood"], "VC")

def drum_table(M):
    bm = bmesh.new(); r = .27; h = .46
    addlathe(bm, [(0, h - .03), (r - .01, h - .03), (r, h - .02), (r, h - .008), (r - .01, h), (0, h)], seg=36, mi=0)
    addlathe(bm, [(r - .03, .03), (r - .03, h - .03)], seg=30, mi=1); addlathe(bm, [(r - .02, 0), (r - .02, .04)], seg=30, mi=2)
    return obj("P_drum", bm, [M["marble"], M["cane"], M["wood"]], "VC", keepuv=False)

def pot(bm, r, h, mi=0, soil=1): addlathe(bm, [(r * .72, 0), (r, h * .95), (r * 1.06, h), (r * .95, h), (r * .93, h - .03)], seg=20, mi=mi, capb=True); addlathe(bm, [(r * .93, h - .03), (0, h - .02)], seg=20, mi=soil)

def leafmesh(bm, base, dirv, L, W, droop, mi, roll=0, heart=False, n=5):
    d = Vector(dirv).normalized(); up = Vector((0, 0, 1)); s = d.cross(up)
    s = s.normalized() if s.length > .05 else Vector((1, 0, 0)); nrm = s.cross(d); s = (s * math.cos(roll) + nrm * math.sin(roll)); rows = []
    for i in range(n + 1):
        t = i / n; w = W * (math.sin(math.pi * min(1, t ** .8 * .97 + .03)) ** .8 if not heart else (1.0 - t) ** .75 * (1 if t > .05 else .55)); c = Vector(base) + d * L * t - up * droop * L * t * t
        rows.append((bm.verts.new(c - s * w / 2 + up * w * .10), bm.verts.new(c - up * w * .06), bm.verts.new(c + s * w / 2 + up * w * .10)))
    for a, b in zip(rows, rows[1:]):
        for q in ((a[0], a[1], b[1], b[0]), (a[1], a[2], b[2], b[1])): f = bm.faces.new(q); f.material_index = mi; f.smooth = True

def fiddle(M, seed=1, h=1.25):
    r = random.Random(seed); bm = bmesh.new(); pot(bm, .17, .30, 0, 1)
    for k in range(3):
        x0, y0 = r.uniform(-.06, .06), r.uniform(-.06, .06); tx, ty = r.uniform(-.22, .22), r.uniform(-.22, .22); hh = h * r.uniform(.75, 1.05)
        pts = [(x0 + tx * t, y0 + ty * t, .27 + hh * t) for t in [i / 6 for i in range(7)]]; addtube(bm, pts, .011, 6, mi=2)
        for i in range(13):
            t = .22 + .78 * i / 12; a = i * 2.4 + k; L = r.uniform(.22, .32); leafmesh(bm, (x0 + tx * t, y0 + ty * t, .27 + hh * t), (math.cos(a), math.sin(a), .55), L, L * .62, r.uniform(.25, .7), 3 if r.random() < .6 else 4, r.uniform(-.4, .4))
    return obj("P_fiddle", bm, [M["pot"], M["soil"], M["stem"], M["leaf"], M["leaf2"]], "VC")

def pothos(M, seed=2, h=1.15):
    r = random.Random(seed); bm = bmesh.new(); pot(bm, .19, .32, 0, 1)
    for i in range(190):
        a = r.uniform(0, 6.28); z = r.uniform(.28, h); rad = .10 + .13 * r.random() + (.05 if z > .5 else 0); b = (math.cos(a) * rad, math.sin(a) * rad, z); L = r.uniform(.07, .12)
        leafmesh(bm, b, (math.cos(a + r.uniform(-.8, .8)), math.sin(a + r.uniform(-.8, .8)), -.6), L, L * .85, .5, 3 if r.random() < .5 else 4, r.uniform(-.7, .7), True, 4)
    for i in range(6): a = i; addtube(bm, [(math.cos(a) * .06, math.sin(a) * .06, .3), (math.cos(a) * .1, math.sin(a) * .1, h)], .009, 5, mi=2)
    return obj("P_pothos", bm, [M["pot"], M["soil"], M["stem"], M["leaf"], M["leaf2"]], "VC")

def blades(M, seed=3, stems=3, h=1.2, n=26, L=.42, name="P_drac", W=.022, matk="leaf3", potr=.16):
    r = random.Random(seed); bm = bmesh.new(); pot(bm, potr, .30, 0, 1)
    for k in range(stems):
        x0, y0 = r.uniform(-.06, .06), r.uniform(-.06, .06); tx, ty = r.uniform(-.14, .14), r.uniform(-.14, .14); hh = h * r.uniform(.7, 1)
        addtube(bm, [(x0, y0, .27), (x0 + tx, y0 + ty, .27 + hh)], .010, 6, mi=2)
        for i in range(n):
            a = r.uniform(0, 6.28); e = r.uniform(-.1, 1.0); l2 = L * r.uniform(.7, 1.15); leafmesh(bm, (x0 + tx, y0 + ty, .27 + hh - r.uniform(0, .10)), (math.cos(a), math.sin(a), e), l2, W, r.uniform(.2, .7), 3, r.uniform(-.5, .5), False, 5)
    return obj(name, bm, [M["pot"], M["soil"], M["stem"], M[matk]], "VC")

def palm(M, seed=5, h=1.7, stems=9, potr=.24):
    r = random.Random(seed); bm = bmesh.new(); pot(bm, potr, .36, 0, 1)
    for k in range(stems):
        x0, y0 = r.uniform(-.13, .13), r.uniform(-.13, .13); a0 = r.uniform(0, 6.28); lean = r.uniform(.05, .35); hh = h * r.uniform(.65, 1.05); top = Vector((x0 + math.cos(a0) * lean, y0 + math.sin(a0) * lean, .3 + hh))
        addtube(bm, [(x0, y0, .3), top], .010, 6, mi=2)
        for f in range(3):
            zt = r.uniform(.45, 1); b = Vector((x0, y0, .3)).lerp(top, zt); a = a0 + r.uniform(-1.6, 1.6); d = Vector((math.cos(a), math.sin(a), r.uniform(.3, .9))).normalized(); FL = r.uniform(.4, .65)
            for i in range(11):
                t = i / 10; c = b + d * FL * t - Vector((0, 0, 1)) * .5 * FL * t * t
                for sg in (-1, 1):
                    sd = Vector((-d.y, d.x, 0)).normalized() * sg + d * .6; leafmesh(bm, c, sd, .20 * (1.1 - t * .6), .020, .5, 3, 0, False, 3)
    return obj("P_palm", bm, [M["pot"], M["soil"], M["stem"], M["leaf2"]], "VC")
