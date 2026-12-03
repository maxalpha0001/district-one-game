# Ambience loops cut from the phone videos + a small door sound.
import numpy as np, subprocess, os
H = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.dirname(os.path.dirname(H)); OUT = os.path.join(os.path.dirname(H), "public", "audio")
SR = 48000
def load(v, a, b):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", f"{SRC}/IMG_{v}.MOV", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def xjoin(parts, d=1.2):
    n = int(d * SR); out = parts[0]
    for p in parts[1:]:
        w = np.linspace(0, 1, n, dtype=np.float32); w = np.sin(w * np.pi / 2) ** 2
        out = np.concatenate([out[:-n], out[-n:] * (1 - w) + p[:n] * w, p[n:]])
    return out
def seamless(x, d=2.0):
    n = int(d * SR); w = np.sin(np.linspace(0, 1, n, dtype=np.float32) * np.pi / 2) ** 2
    head = x[:n] * w + x[-n:] * (1 - w); return np.concatenate([head, x[n:-n]])
def norm(x, rms=0.06):
    x = x - x.mean(); hp = x - np.convolve(x, np.ones(64) / 64, 'same')   # remove handling rumble
    x = .35 * x + .65 * hp if False else x
    return x * (rms / (np.sqrt((x ** 2).mean()) + 1e-9))
def stereo(x):
    # gentle decorrelation so the room feels wide on headphones
    d = int(.011 * SR); r = np.concatenate([np.zeros(d, np.float32), x[:-d]])
    return np.stack([x * .9 + r * .1, x * .1 + r * .9], 1)
def save(name, x):
    x = np.clip(x, -.98, .98).astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "highpass=f=70", "-c:a", "libmp3lame", "-b:a", "128k", os.path.join(OUT, name)], input=x.tobytes(), check=True)
    print(name, len(x) / SR)
inside = xjoin([load("7912", 7.0, 31.8), load("7918", 13.0, 29.6), load("7919", 14.0, 25.8)])
outside = xjoin([load("7919", 0.2, 8.6), load("7918", 0.2, 7.8), load("7912", 0.1, 3.6)], .8)
save("ambience_inside.mp3", stereo(seamless(norm(inside, .055))))
save("ambience_outside.mp3", stereo(seamless(norm(outside, .05), 1.5)))
# door: latch click + soft whoosh of a glass door
t = np.arange(int(.9 * SR)) / SR; rng = np.random.default_rng(2)
click = rng.standard_normal(len(t)) * np.exp(-t * 90) * .5
thump = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 25) * .35
wh = np.convolve(rng.standard_normal(len(t)), np.ones(40) / 40, 'same') * np.sin(np.pi * np.clip(t / .8, 0, 1)) * .25
save("door.mp3", stereo((click + thump + wh).astype(np.float32) * .6))
