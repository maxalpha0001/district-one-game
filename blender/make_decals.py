# Logos, menu board, neon lettering, photo crops
import numpy as np, cv2, os, json
from PIL import Image, ImageOps, ImageDraw, ImageFont, features
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.dirname(os.path.dirname(HERE)); T = HERE + "/tex/"
W = "C:/Windows/Fonts/"
def photo(n): return np.array(ImageOps.exif_transpose(Image.open(f"{SRC}/IMG_{n}.JPG.jpeg")).convert("RGB"))
def warp(img, pts, w, h):
    M = cv2.getPerspectiveTransform(np.float32(pts), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_AREA)

# --- district one logo: pulled from the sign in 7910 (ink is darker than the blown out box)
im = photo("7942")
g = im[1858:2090, 2000:2420].astype(np.float32).mean(2)
g = cv2.resize(g, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC); g = cv2.GaussianBlur(g, (0, 0), 4)
a = np.clip((185 - g) / 60, 0, 1); a = cv2.GaussianBlur(a, (0, 0), 1.5); a = np.clip((a - .35) / .3, 0, 1)
ys, xs = np.where(a > .5); y0, y1, x0, x1 = ys.min() - 8, ys.max() + 9, xs.min() - 8, xs.max() + 9
ys, xs = np.where(a > .5); a = a[max(ys.min() - 8, 0):ys.max() + 9, max(xs.min() - 8, 0):xs.max() + 9]
q = a.shape[1] / 600
def clr(x0, y0, x1, y1): a[int(y0 * q):int(y1 * q), int(x0 * q):int(x1 * q)] = 0
clr(0, 0, 600, 27); clr(160, 0, 600, 55); clr(115, 27, 160, 33); clr(332, 50, 440, 84); clr(440, 50, 495, 78); clr(538, 50, 600, 80); clr(415, 108, 437, 132); clr(160, 55, 330, 60)
cv2.circle(a, (int(366 * q), int(46 * q)), int(11.5 * q), 1.0, -1); cv2.rectangle(a, (int(356 * q), int(84 * q)), (int(375 * q), int(150 * q)), 1.0, -1); clr(398, 70, 440, 84)
a = cv2.GaussianBlur(a, (0, 0), 3); a = np.clip((a - .4) / .2, 0, 1)
ys, xs = np.where(a > .5); a = a[max(ys.min() - 8, 0):ys.max() + 9, max(xs.min() - 8, 0):xs.max() + 9]
Image.fromarray((a * 255).astype(np.uint8)).save(T + "logo_a.png"); print("logo", a.shape)
logoA = Image.fromarray((a * 255).astype(np.uint8))

def paste_logo(img, cx, cy, w, col):
    h = int(w * logoA.height / logoA.width); m = logoA.resize((w, h), Image.LANCZOS); img.paste(Image.new("RGB", (w, h), col), (int(cx - w / 2), int(cy - h / 2)), m)

# light box
b = Image.new("RGB", (1600, 500), (255, 250, 238)); paste_logo(b, 800, 255, 560, (52, 46, 38)); b.save(T + "sign_box.png")
# vertical light sign
b = Image.new("RGB", (256, 1400), (255, 251, 244)); d = ImageDraw.Draw(b); ft = ImageFont.truetype(W + "segoeuisl.ttf", 78)
for i, c in enumerate("district one"): d.text((128, 170 + i * 95), c, font=ft, fill=(70, 66, 60), anchor="mm")
b.save(T + "sign_v1.png")
b = Image.new("RGB", (256, 1400), (255, 251, 244)); d = ImageDraw.Draw(b)
for i, c in enumerate(["[#]", "c", "o", "f", "f", "e", "e"]): d.text((128, 250 + i * 150), c, font=ft, fill=(70, 66, 60), anchor="mm")
b.save(T + "sign_v2.png")
# mirror A-board
b = Image.new("RGBA", (700, 1200), (255, 255, 255, 0)); d = ImageDraw.Draw(b); f2 = ImageFont.truetype(W + "BOOKOSB.TTF" if os.path.exists(W + "BOOKOSB.TTF") else W + "georgiab.ttf", 74); c = (196, 160, 132, 255)
d.text((350, 205), "YOU LOOK", font=f2, fill=c, anchor="mm"); d.text((350, 285), "GOOD TODAY", font=f2, fill=c, anchor="mm")
d.ellipse((260, 440, 440, 620), outline=(225, 215, 205, 255), width=14); d.arc((300, 480, 400, 585), 10, 170, fill=(225, 215, 205, 255), width=12)
d.line((325, 480, 325, 520), fill=(225, 215, 205, 255), width=12); d.line((375, 480, 375, 520), fill=(225, 215, 205, 255), width=12)
lw = 210; lh = int(lw * logoA.height / logoA.width); b.paste(Image.new("RGBA", (lw, lh), (230, 224, 216, 255)), (245, 850), logoA.resize((lw, lh), Image.LANCZOS)); b.save(T + "aboard.png")

# Devanagari neon (rendered by a browser for correct shaping, see neon_src.png)
b = Image.open(HERE + "/neon_src.png").convert("L"); bb = b.point(lambda v: 255 if v > 60 else 0).getbbox(); b.crop((bb[0] - 10, bb[1] - 10, bb[2] + 10, bb[3] + 10)).save(T + "neon_a.png")

# menu board (prices transcribed from the counter menu)
MENU = [("classics", "warm / iced", [("espresso", "160", "180"), ("americano", "170", "190"), ("aerocano", "", "190"), ("macchiato", "170", ""), None, ("cortado", "200", "220"), ("flat white", "200", ""), ("cappuccino", "200", "220"), ("latte", "200", "220"), None, ("spanish latte", "220", "240"), ("mocha", "240", "260"), ("white mocha", "240", "260"), None, ("berry black", "", "220"), ("orange black", "", "220"), ("espresso tonic", "", "240"), None, ("house cold coffee", "", "250")]),
        ("kombucha", "", [("atmosphere kombucha", "", "220")]), ("hot chocolate", "", [("four square", "", "240"), ("dark", "", "230")]),
        ("teas", "", [("chamomile mint", "", "120"), ("hibiscus spiced", "", "120"), ("rose black", "", "120"), ("blue pea + mint", "", "120")])]
MENU2 = [("cold brews", "", [("straight up", "", "200"), ("orange cold brew", "", "220"), ("cranberry cold brew", "", "220"), ("cold brew ginger ale", "", "240"), ("yuzu", "", "250")]),
         ("matcha", "", [("iced matcha latte", "", "320"), ("coconut matcha", "", "320"), ("strawberry matcha", "", "340"), ("mango matcha", "", "340")]),
         ("signatures*", "", [("orange espresso", "", "230"), ("madagascar", "", "250"), ("old fashioned", "", "250"), ("nostalgia", "", "250"), ("cranberry nation", "", "250"), ("coco cloud espresso", "", "260"), ("mont blanc", "", "270"), ("irish cream cold brew", "", "270")]),
         ("slow bar", "", [("V60 / origami / kalita", "", "250")]), ("extras", "", [("almond / oat milk", "", "60"), ("cold foam", "", "60"), ("extra espresso shot", "", "60")])]
b = Image.new("RGB", (900, 1300), (235, 246, 255)); d = ImageDraw.Draw(b)
fh = ImageFont.truetype(W + "seguisb.ttf", 34); fi = ImageFont.truetype(W + "ariali.ttf", 22)
def col(x, menu, y):
    for t, s, items in menu:
        d.text((x, y), t, font=fh, fill=(20, 26, 40)); d.text((x + 350, y + 10), s, font=fi, fill=(30, 36, 50), anchor="ra"); y += 48
        for it in items:
            if it is None: y += 16; continue
            d.text((x, y), it[0], font=fi, fill=(30, 36, 50)); d.text((x + 280, y), it[1], font=fi, fill=(30, 36, 50), anchor="ra"); d.text((x + 360, y), it[2], font=fi, fill=(30, 36, 50), anchor="ra"); y += 28
        y += 26
col(50, MENU, 50); col(485, MENU2, 50); paste_logo(b, 740, 1200, 170, (20, 26, 40)); b.save(T + "menu.png")

# display-case contents: rectified from 7938 and a cleaned copy
im = photo("7938"); k = 2312 / 1400; ox, oy = 3400, 2300
P = lambda x, y: [ox + x * k, oy + y * k]
c = warp(im, [P(66, 400), P(728, 388), P(742, 990), P(74, 1090)], 1200, 1080); Image.fromarray(c).save(T + "display.png")
# lit cabinet shelf, rectified from 7938
k = 2700 / 1400; ox, oy = 300, 1100
sh = warp(im, [P(455, 360), P(812, 362), P(812, 628), P(452, 622)], 700, 520)
pat = sh[325:520, 305:348]; pat = np.hstack([pat, pat[:, ::-1]] * 2)
sh[325:520, 530:700] = pat[:, :170]; sh[0:40, 360:] = sh[0:40, 20:360][:, ::-1]
Image.fromarray(sh).save(T + "shelf.png")
# exterior photo used for camera-projection on the upper facade
e = Image.fromarray(photo("7942")); e = e.resize((2142, 2856), Image.LANCZOS)
# blur the parked car's number plate before shipping anything derived from this photo
pl = (int(712 / 900 * 2142), int(785 / 900 * 2142), int(765 / 900 * 2142), int(830 / 900 * 2142))
from PIL import ImageFilter
e.paste(e.crop(pl).filter(ImageFilter.GaussianBlur(18)), pl); e.save(T + "facade.png")
# neon outline for build.py (Blender's python has no OpenCV)
a = cv2.imread(T + "neon_a.png", 0); h, w = a.shape; a = cv2.GaussianBlur(a, (0, 0), 2)
cs, hi = cv2.findContours((a > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
json.dump(dict(w=w, h=h, c=[cv2.approxPolyDP(c, 1.3, True)[:, 0].tolist() for c in cs]), open(HERE + "/neon.json", "w"))
