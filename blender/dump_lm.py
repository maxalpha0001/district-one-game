import bpy, numpy as np, os
H = os.path.dirname(bpy.data.filepath)
for z in ("in", "out"):
    im = bpy.data.images.load(os.path.join(H, f"lm_{z}.exr")); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]
    np.save(os.path.join(H, f"lm_{z}.npy"), a.astype(np.float16)); print(z, np.percentile(a[..., :3][a[..., 3] > 0], [50, 90, 99, 99.9]), (a[..., 3] > 0).mean())
