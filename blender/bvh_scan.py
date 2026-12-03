# Quick look at each mocap clip: duration, hips height and speed over time (1 s buckets)
import numpy as np, glob, os
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mocap", "*.bvh"))):
    txt = open(f).read(); h, m = txt.split("MOTION")
    lines = m.strip().splitlines(); n = int(lines[0].split()[1]); ft = float(lines[1].split()[2])
    d = np.array([[float(v) for v in l.split()[:3]] for l in lines[2:2 + n]])
    S = 0.056444  # CMU units -> metres (1/0.45 inch)
    y = d[:, 1] * S; xz = d[:, [0, 2]] * S
    sp = np.r_[0, np.linalg.norm(np.diff(xz, axis=0), axis=1) / ft]
    step = int(1 / ft)
    rows = [f"{i // step:3d}s h{y[i:i + step].mean():.2f} v{sp[i:i + step].mean():.2f}" for i in range(0, n, step)]
    print(os.path.basename(f), f"{n * ft:.1f}s", " | ".join(rows))
