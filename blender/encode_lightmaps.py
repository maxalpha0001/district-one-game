# lm_*.npy (float HDR, from dump_lm.py) -> denoised, sRGB encoded 8-bit WebP lightmaps
import numpy as np, cv2, os, json
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(H), "public", "scene")
S_LM = 4.0          # stored = srgb(E / S_LM)
def srgb(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 0), 1 / 2.4) - .055)
meta = {}
for z, out_res in (("in", 4096), ("out", 2048)):
    a = np.load(os.path.join(H, f"lm_{z}.npy")).astype(np.float32)[..., :3]
    # edge-aware denoise in log space (path traced noise is multiplicative)
    lg = np.log1p(a * 8)
    d = cv2.bilateralFilter(lg, 9, .35, 3.5)
    d = cv2.bilateralFilter(d, 7, .2, 2.0)
    e = np.expm1(d) / 8
    if e.shape[0] != out_res: e = cv2.resize(e, (out_res, out_res), interpolation=cv2.INTER_AREA)
    s = srgb(np.clip(e / S_LM, 0, 1)); s = s + (np.random.default_rng(1).random(s.shape) - .5) / 255   # dither
    img = (np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, f"lm_{z}.webp"), img[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 92])
    cv2.imwrite(os.path.join(OUT, f"lm_{z}_m.webp"), cv2.resize(img, (out_res // 2, out_res // 2), interpolation=cv2.INTER_AREA)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 90])
    meta[z] = float(np.percentile(e, 99.9)); print(z, meta[z])
json.dump(dict(S_LM=S_LM, p999=meta), open(os.path.join(OUT, "lm_meta.json"), "w"))
