// Sound design: footsteps everywhere, and inside the shop a generative music box over the shop's own sounds.
export class SoundScape {
  constructor() { this.ctx = null; this.inside = 0; this.lastStep = 0; this.cafe = 0; this.swell = false; }

  async start() {
    const ctx = this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    this.master = ctx.createGain(); this.master.gain.value = 0.9; this.master.connect(ctx.destination);
    // a soft room reverb, built from shaped noise (no files needed)
    this.verb = ctx.createConvolver(); this.verb.buffer = this.impulse(2.8, 2.6);
    this.verbIn = ctx.createGain(); this.verbIn.gain.value = 1; this.verbIn.connect(this.verb).connect(this.master);
    // music bus (inside only)
    this.music = ctx.createGain(); this.music.gain.value = 0; this.music.connect(this.master);
    this.musicLP = ctx.createBiquadFilter(); this.musicLP.type = 'lowpass'; this.musicLP.frequency.value = 9000;
    // the music lives in the music box: a positional source that is faint across the room and full up close
    this.panner = ctx.createPanner(); this.panner.panningModel = 'equalpower'; this.panner.distanceModel = 'inverse';
    this.panner.refDistance = 0.55; this.panner.rolloffFactor = 1.9; this.panner.maxDistance = 30;
    this.musicLP.connect(this.panner).connect(this.music);
    this.room = ctx.createGain(); this.room.gain.value = 0.045; this.musicLP.connect(this.room).connect(this.music);   // a whisper of it everywhere inside
    this.musicSend = ctx.createGain(); this.musicSend.gain.value = 0.22; this.panner.connect(this.musicSend).connect(this.verbIn);
    // shop sounds (inside only)
    this.shop = ctx.createGain(); this.shop.gain.value = 0; this.shop.connect(this.master);
    try {
      const buf = await ctx.decodeAudioData(await (await fetch(import.meta.env.BASE_URL + 'audio/ambience_inside.mp3')).arrayBuffer());
      const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true;
      const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 5200;   // keep it in the background
      s.connect(lp).connect(this.shop); s.start(0, Math.random() * buf.duration);
    } catch (e) { /* shop loop is optional */ }
    this.nextNote = ctx.currentTime + 0.5; this.bar = 0; this.step = 0;
    this.timer = setInterval(() => this.schedule(), 80);
  }

  impulse(sec, decay) {
    const ctx = this.ctx, n = Math.floor(ctx.sampleRate * sec), b = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, decay); }
    return b;
  }

  // ---------------------------------------------------------------- music box
  // A slow, gentle piece in D major. A comb tine is a sine with quickly decaying, slightly inharmonic overtones.
  tine(freq, when, vel) {
    const ctx = this.ctx, out = ctx.createGain(); out.gain.value = 0; out.connect(this.musicLP);
    const pan = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
    if (pan) { pan.pan.value = (Math.log2(freq / 600)) * 0.35; out.disconnect(); out.connect(pan).connect(this.musicLP); }
    const partials = [[1, 1, 3.2], [3.01, 0.22, 1.1], [5.93, 0.08, 0.5], [8.94, 0.035, 0.3]];
    for (const [r, a, d] of partials) {
      const o = ctx.createOscillator(); o.type = 'sine'; o.frequency.value = freq * r * (1 + (Math.random() - 0.5) * 0.0015);
      const g = ctx.createGain(); g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(a * vel, when + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, when + d);
      o.connect(g).connect(out); o.start(when); o.stop(when + d + 0.05);
    }
    out.gain.setValueAtTime(0.16, when);
  }

  schedule() {
    const ctx = this.ctx; if (!ctx) return;
    const beat = 60 / 66;                       // unhurried
    const D = 293.66, scale = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24];   // D major pentatonic, two octaves
    const chords = [[0, 4, 7], [-3, 0, 4], [-5, -1, 2], [-7, -3, 0], [0, 4, 7], [-3, 0, 4], [2, 5, 9], [-5, -1, 2]];
    const hz = (semi) => D * Math.pow(2, semi / 12);
    while (this.nextNote < ctx.currentTime + 0.6) {
      const t = this.nextNote, s = this.step % 8, ch = chords[this.bar % chords.length];
      // bass tine on the downbeat, broken chord in the middle, a wandering melody above
      if (s === 0) this.tine(hz(ch[0] - 12), t, 0.55);
      if (s === 2 || s === 6) this.tine(hz(ch[1]), t + 0.01, 0.32);
      if (s === 4) this.tine(hz(ch[2]), t, 0.3);
      if (Math.random() < (s % 2 ? 0.35 : 0.7)) {
        this.mel = this.mel ?? 4; this.mel = Math.max(2, Math.min(scale.length - 1, this.mel + [-2, -1, -1, 0, 1, 1, 2][(Math.random() * 7) | 0]));
        this.tine(hz(scale[this.mel] + 12), t + (Math.random() * 0.012), 0.42 + Math.random() * 0.18);
      }
      this.nextNote += beat / 2 * (1 + (Math.random() - 0.5) * 0.04);   // tiny human rubato
      this.step++; if (this.step % 8 === 0) this.bar++;
    }
  }

  // ---------------------------------------------------------------- footsteps
  // A short noise burst shaped by the surface: gritty asphalt / pavement outside, hard stone tiles inside.
  footstep(surface, intensity = 1) {
    const ctx = this.ctx; if (!ctx) return;
    const t = ctx.currentTime, n = Math.floor(ctx.sampleRate * 0.22), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
    const tile = surface === 'tile';
    for (let i = 0; i < n; i++) {
      const x = i / ctx.sampleRate;
      const heel = Math.exp(-x * (tile ? 70 : 45)), toe = x > 0.075 ? Math.exp(-(x - 0.075) * (tile ? 90 : 55)) * 0.55 : 0;
      const grit = tile ? 0 : (Math.random() < 0.02 ? (Math.random() * 2 - 1) * 1.5 : 0) * Math.exp(-x * 14);
      d[i] = (Math.random() * 2 - 1) * (heel + toe) + grit;
    }
    const s = ctx.createBufferSource(); s.buffer = b; s.playbackRate.value = 0.9 + Math.random() * 0.2;
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = tile ? 1900 + Math.random() * 400 : 900 + Math.random() * 300; bp.Q.value = tile ? 1.1 : 0.7;
    const lo = ctx.createBiquadFilter(); lo.type = 'lowshelf'; lo.frequency.value = 160; lo.gain.value = tile ? 6 : 9;
    const g = ctx.createGain(); g.gain.value = (tile ? 0.5 : 0.62) * intensity * (0.8 + Math.random() * 0.3);
    s.connect(bp).connect(lo).connect(g); g.connect(this.master);
    const send = ctx.createGain(); send.gain.value = tile ? 0.25 : 0.08; g.connect(send).connect(this.verbIn);
    s.start(t);
  }

  // inside: 0 (street) .. 1 (in the shop). door: 0..1 open
  update(inside, door, cam, src) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime, L = this.ctx.listener;
    if (cam) {
      const p = cam.position, f = { x: -Math.sin(cam.rotation.y), y: 0, z: -Math.cos(cam.rotation.y) };
      if (L.positionX) { L.positionX.value = p.x; L.positionY.value = p.y; L.positionZ.value = p.z; L.forwardX.value = f.x; L.forwardY.value = f.y; L.forwardZ.value = f.z; L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0; }
      else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, 0, 1, 0); }
    }
    if (src) { if (this.panner.positionX) { this.panner.positionX.value = src.x; this.panner.positionY.value = src.y + 0.07; this.panner.positionZ.value = src.z; } else this.panner.setPosition(src.x, src.y + 0.07, src.z); }
    const heard = Math.max(inside, (1 - inside) * door * 0.15);   // only a hint escapes through the open door
    this.music.gain.setTargetAtTime(0.5 * heard, t, 0.6);
    this.musicLP.frequency.setTargetAtTime(inside > 0.5 ? 9000 : 1200 + 3000 * door, t, 0.3);
    // the shop's own sounds stay silent until the coffee pours; then they are part of the room
    this.shop.gain.setTargetAtTime(0.42 * inside * this.cafe, t, 0.6);
    if (!this.swell) this.room.gain.setTargetAtTime(0.045 + 0.05 * this.cafe, t, 0.8);
  }

  // door hardware: the handle being taken, and the soft latch as the closer brings it home
  click(freq, dur, gain) {
    const ctx = this.ctx; if (!ctx) return; const n = Math.floor(ctx.sampleRate * dur), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < n; i++) { const x = i / ctx.sampleRate; d[i] = ((Math.random() * 2 - 1) * Math.exp(-x * 220) + Math.sin(2 * Math.PI * freq * x) * Math.exp(-x * 60) * 0.6); }
    const s = ctx.createBufferSource(); s.buffer = b; const g = ctx.createGain(); g.gain.value = gain; s.connect(g).connect(this.master); const v = ctx.createGain(); v.gain.value = 0.3; g.connect(v).connect(this.verbIn); s.start();
  }
  handle() { this.click(1450, 0.12, 0.25); }
  latch() { this.click(900, 0.18, 0.4); setTimeout(() => this.click(2200, 0.06, 0.15), 70); }

  // the pour: the cafe sounds rise and the music swells to fill the shot
  pour() {
    if (!this.ctx) return; const t = this.ctx.currentTime;
    this.cafe = 1; this.swell = true;
    this.shop.gain.cancelScheduledValues(t); this.shop.gain.setTargetAtTime(0.42, t, 1.4);
    this.room.gain.cancelScheduledValues(t); this.room.gain.setTargetAtTime(0.5, t, 1.8);
    this.music.gain.cancelScheduledValues(t); this.music.gain.setTargetAtTime(0.75, t, 1.8);
    this.musicLP.frequency.setTargetAtTime(9000, t, 0.5);
  }
  // back in the shop afterwards: the music returns to the speaker, the cafe sounds stay
  settle() { this.swell = false; this.duck(0, 2); }

  duck(amount, sec = 1.2) {   // lower everything during the coffee film
    if (!this.ctx) return; this.master.gain.setTargetAtTime(0.9 * (1 - amount), this.ctx.currentTime, sec / 3);
  }
}
