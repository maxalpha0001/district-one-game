# Builds every texture from the reference photos + procedural noise.
import numpy as np, cv2, os
from PIL import Image, ImageOps, ImageDraw
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.dirname(os.path.dirname(HERE)); T = HERE + "/tex/"
os.makedirs(T, exist_ok=True)
rng = np.random.default_rng(7)

def photo(n): return np.array(ImageOps.exif_transpose(Image.open(f"{SRC}/IMG_{n}.JPG.jpeg")).convert("RGB")).astype(np.float32) / 255
def save(n, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(T + n)
def warp(img, pts, w, h):
    M = cv2.getPerspectiveTransform(np.float32(pts), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_AREA)
def noise(n, base, octs, pers=.55, seed=0):
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); amp = 1; tot = 0
    for k in range(octs):
        f = min(base * 2 ** k, n); g = r.random((f, f)).astype(np.float32); g = np.pad(g, ((2, 3), (2, 3)), mode='wrap')
        x = ((np.arange(n) + .5) / n * f + 2 - .5).astype(np.float32); mx, my = np.meshgrid(x, x)
        o += amp * cv2.remap(g, mx, my, cv2.INTER_CUBIC); tot += amp; amp *= pers
    o /= tot; return (o - o.min()) / (o.max() - o.min())
def tile_blend(a, m=.2):
    h, w = a.shape[:2]; bx, by = int(w * m), int(h * m)
    r = np.linspace(0, 1, bx)[None, :, None]; b = a[:, :w - bx].copy(); b[:, :bx] = a[:, :bx] * r + a[:, w - bx:] * (1 - r); a = b
    r = np.linspace(0, 1, by)[:, None, None]; b = a[:h - by].copy(); b[:by] = a[:by] * r + a[h - by:] * (1 - r); return b.astype(np.float32)
def nrm(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * .5 + .5
def delight(a, s): return a / np.maximum(cv2.GaussianBlur(a, (0, 0), s), .02)
def up(a, n): return cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC)

# patterned tile: 4-fold symmetric, rebuilt from a rectified real tile
f = 1612 / 1200; im = photo("7914"); ox, oy = 1200, 4100
t2 = warp(im, [[ox + 254 * f, oy + 416 * f], [ox + 494 * f, oy + 402 * f], [ox + 491 * f, oy + 551 * f], [ox + 228 * f, oy + 571 * f]], 512, 512)
t1 = warp(im, [[ox + 157 * f, oy + 980 * f], [ox + 476 * f, oy + 957 * f], [ox + 473 * f, oy + 1200 * f], [ox + 119 * f, oy + 1200 * f]], 512, 400)
Image.fromarray((np.vstack([t2, t1]) * 255).astype('uint8')).save(T + "_dbg_tile.png")

# plaster from a real wall patch
w = photo("7928")[800:2300, 300:1800]; w = cv2.resize(w, (1400, 1400), interpolation=cv2.INTER_AREA)
d = up(tile_blend(delight(w, 60), .25), 1024); d = cv2.GaussianBlur(d, (0, 0), 1.0)
d = d.mean(2, keepdims=True) * .7 + d * .3
n1 = noise(1024, 3, 6, .6, 1); n2 = noise(1024, 8, 5, .6, 2)
save("plaster.png", np.array([.80, .745, .665]) * (1 + (d - 1) * 1.6) * (.93 + .14 * n1[..., None]))
save("plaster_n.png", nrm(cv2.GaussianBlur(n2, (0, 0), 1.5) + .35 * noise(1024, 24, 4, .6, 3) + 1.2 * (d.mean(2) - 1), 9))

# slate tiles rectified from the real floor
def slatep(p):
    q = warp(im, [[ox + u * f, oy + v_ * f] for u, v_ in p], 1024, 1024); q = cv2.GaussianBlur(q, (0, 0), .8)
    L = q.mean(2); low = cv2.GaussianBlur(L, (0, 0), 260); L = L / low; c = q / np.maximum(L * low, .02)[..., None]; c = c / c.mean((0, 1)) 
    fine = noise(1024, 64, 4, .8, 12) - .5
    return np.clip(.265 * (L + .13 * fine)[..., None] * (1 + (c - 1) * .6) * np.array([.985, 1, 1.015]), 0, 1)
save("slate0.png", slatep([[232, 575], [756, 545], [800, 930], [166, 968]]))
save("slate1.png", slatep([[320, 72], [703, 56], [718, 247], [280, 279]]))
save("slate2.png", slatep([[232, 575], [756, 545], [800, 930], [166, 968]])[::-1, ::-1]); save("slate3.png", slatep([[320, 72], [703, 56], [718, 247], [280, 279]])[:, ::-1])
sl = slatep([[232, 575], [756, 545], [800, 930], [166, 968]]).mean(2).astype(np.float32)
save("slate_n.png", nrm(noise(1024, 10, 6, .65, 33) + .6 * noise(1024, 3, 4, .6, 34) + tile_blend(sl[..., None], .0)[..., 0] * 1.5 if False else noise(1024, 10, 6, .65, 33) + .6 * noise(1024, 3, 4, .6, 34), 7))
g = t2 / cv2.GaussianBlur(t2, (0, 0), 200); q = g[:256, :256]; q = np.hstack([q, q[:, ::-1]]); q = np.vstack([q, q[::-1]])
save("pattern.png", np.clip(q * np.array([.74, .715, .665]), 0, 1))

# wood
W = 1024; y = np.arange(W)[:, None] / W; x = np.arange(W)[None, :] / W
warpn = noise(W, 3, 4, .5, 5) * .06; plank = noise(W, 2, 3, .5, 6)
fib = cv2.resize(np.random.default_rng(3).random((W, 24)).astype(np.float32), (W, W), interpolation=cv2.INTER_CUBIC)
yy = ((y + warpn) * W).astype(np.float32); xx = np.broadcast_to(x * W, (W, W)).astype(np.float32)
ring = .5 + .5 * np.sin((y + warpn * 1.6 + .03 * plank) * 2 * np.pi * 13)
fib = cv2.remap(fib, xx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
pore = cv2.GaussianBlur(np.random.default_rng(9).random((W, W)).astype(np.float32), (0, 0), sigmaX=12, sigmaY=.7); pore = (pore - pore.mean()) / pore.std()
v = .5 + .22 * (ring - .5) + .25 * (fib - .5) + .18 * (plank - .5) - .05 * np.clip(pore, 0, 3)
c0 = np.array([.17, .085, .045]); c1 = np.array([.44, .25, .14])
save("wood.png", c0 + (c1 - c0) * np.clip(v, 0, 1)[..., None]); save("wood_n.png", nrm(v.astype(np.float32), 2.5))

# marble from a real table top
m = photo("7926"); k = m.shape[1] / 900
mm = delight(warp(m, [[95 * k, 830 * k], [285 * k, 800 * k], [250 * k, 930 * k], [60 * k, 960 * k]], 700, 700), 70)
mm = up(tile_blend(mm, .25), 1024); mm = mm.mean(2, keepdims=True) * .55 + mm * .45
save("marble.png", np.array([.86, .845, .81]) * np.power(np.clip(mm, 0, 1.15), 1.15))

# cane webbing with holes (rgba)
def cane(n=512, cells=8):
    N = n * 2; S = N // cells; img = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(img)
    for i in range(-cells, cells * 2 + 1):
        p = i * S
        for o in (-.12, .12):
            dr.line([(p + o * S, 0), (p + o * S, N)], fill=235, width=int(S * .15)); dr.line([(0, p + o * S), (N, p + o * S)], fill=215, width=int(S * .15))
        dr.line([(p + S / 2, 0), (p + S / 2 + N, N)], fill=190, width=int(S * .15)); dr.line([(p + S / 2, 0), (p + S / 2 - N, N)], fill=175, width=int(S * .15))
    a = np.array(img.resize((n, n), Image.LANCZOS)).astype(np.float32) / 255
    return np.dstack([np.array([.80, .66, .44]) * (a[..., None] * .75 + .3), np.clip(a * 2.2 - .35, 0, 1)])
save("cane.png", cane())

# jute lampshade from the real lamp
j = photo("7938"); k = j.shape[1] / 1200
jj = delight(warp(j, [[350 * k, 235 * k], [440 * k, 235 * k], [440 * k, 318 * k], [350 * k, 318 * k]], 900, 830), 60).mean(2, keepdims=True)
jj = up(tile_blend(jj, .2), 1024).reshape(1024, 1024, 1)
save("jute.png", np.array([.80, .62, .36]) * np.power(np.clip(jj, 0, 1.5), 1.4))
# rattan cupboard panel
a = .5 + .5 * np.sin(np.arange(512) / 512 * 2 * np.pi * 64)
gr = (a[:, None] * .5 + a[None, :] * .5) * .7 + .3 * noise(512, 32, 3, .6, 8)
save("rattan.png", np.array([.72, .53, .32]) * (.45 + .75 * gr[..., None]))

# dark green kit-kat tiles
N = 1024; cols, rows = 16, 4; alb = np.zeros((N, N, 3), np.float32); ht = np.zeros((N, N), np.float32); rough = np.ones((N, N), np.float32) * .85
cw, ch = N / cols, N / rows; gw = 3.2; fb = noise(N, 20, 4, .6, 71)
for r in range(rows):
    for c in range(cols):
        x0, x1 = int(c * cw + gw), int((c + 1) * cw - gw); y0, y1 = int(r * ch + gw), int((r + 1) * ch - gw)
        s = .85 + .35 * rng.random(); alb[y0:y1, x0:x1] = np.array([.047, .075, .072]) * s; ht[y0:y1, x0:x1] = 1; rough[y0:y1, x0:x1] = .22 + .1 * rng.random()
alb = np.power(alb, 1 / 2.2) * (.9 + .2 * fb[..., None]); g = (1 - ht)[..., None]
save("kitkat.png", alb * (1 - g) + g * np.array([.60, .555, .51]) * (.9 + .2 * fb[..., None]))
save("kitkat_n.png", nrm(cv2.GaussianBlur(ht, (0, 0), 2) + .05 * fb, 3))
save("kitkat_r.png", np.dstack([np.zeros_like(rough), rough, np.zeros_like(rough)]))

def coursed(name, rows, cols, gap, base, colfn, seed, ns):
    alb = np.zeros((N, N, 3), np.float32) + np.array(base, np.float32); ht = np.zeros((N, N), np.float32); R = np.random.default_rng(seed)
    for r in range(rows):
        off = (r % 2) * N / cols / 2; y0, y1 = int(r * N / rows + gap), int((r + 1) * N / rows - gap)
        for c in range(cols):
            col = colfn(R); h = .8 + .2 * R.random()
            xs = np.arange(int(c * N / cols + off + gap), int((c + 1) * N / cols + off - gap)) % N
            alb[y0:y1, xs] = col; ht[y0:y1, xs] = h
    nn = noise(N, 16, 6, .65, seed + 1)
    save(name + ".png", np.clip(alb, 0, 1) * (.68 + .64 * nn[..., None])); save(name + "_n.png", nrm(cv2.GaussianBlur(ht, (0, 0), 2.5) + .33 * noise(N, 24, 5, .65, seed + 2), ns))
coursed("terracotta", 12, 2, 4, [.36, .30, .26], lambda R: np.array([.50 + R.normal() * .015, .255, .175]) * (.8 + .4 * R.random()), 81, 3)
coursed("brick", 14, 4, 5, [.42, .36, .32], lambda R: np.array([.47 + .05 * R.normal(), .215 + .02 * R.normal(), .15]) * (.75 + .45 * R.random()), 91, 4)

a = noise(1024, 128, 3, .8, 101); b = noise(1024, 3, 5, .6, 102)
save("asphalt.png", np.array([.36, .335, .30]) * (.55 + .55 * a[..., None]) * (.8 + .4 * b[..., None])); save("asphalt_n.png", nrm(a + .2 * b, 7))
a = noise(1024, 4, 8, .62, 111); b = noise(1024, 40, 4, .7, 112)
save("concrete.png", np.array([.52, .47, .41]) * (.6 + .5 * a[..., None]) * (.85 + .3 * b[..., None])); save("concrete_n.png", nrm(a + .5 * b, 7))

def voro(n, c, seed):
    r = np.random.default_rng(seed); p = r.random((c * c, 2)) * n; p = np.vstack([p + [i * n, jj * n] for i in (-1, 0, 1) for jj in (-1, 0, 1)])
    yy, xx = np.mgrid[0:n, 0:n]; dd, _ = cKDTree(p).query(np.dstack([xx, yy]).reshape(-1, 2), k=2); return (dd[:, 1] - dd[:, 0]).reshape(n, n).astype(np.float32)
save("leather_n.png", nrm(np.clip(voro(512, 42, 3) / 5, 0, 1) + .8 * noise(512, 3, 4, .6, 5), 2.2))
s = np.sin(np.arange(512) / 512 * 2 * np.pi * 64); q = np.sign(np.sin(np.arange(512) / 512 * 2 * np.pi * 32))
save("fabric_n.png", nrm(((s[None, :] * q[:, None]) * .5 + .3 * noise(512, 64, 2, .5, 6)).astype(np.float32), 1.2))
t = np.arange(512) / 512
save("rope_n.png", nrm((np.repeat(np.abs(np.sin(t * np.pi * 16))[:, None], 512, 1) + .35 * np.sin((t[:, None] * 16 + t[None, :] * 24) * 2 * np.pi)).astype(np.float32), 2.5))
print("ok")
