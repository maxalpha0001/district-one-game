// God of War style artifacts: a thin golden beam of light marks each one, a bright point caps it, sparks
// circle its base and a ripple spreads across the surface. Walk up and face it: a floating "Pick up" prompt
// appears beside it. Picking it up plays a chime, collapses the beam into a burst of sparks, slides an
// "Artifact" card in on the left with the set progress, and writes the entry (with its lore) into the journal.
// Finishing a set shows a "Set complete" banner. Progress is saved in localStorage.
import * as THREE from 'three';
import { ChatWindow } from './chat.js';

const GOLD = new THREE.Color(1.0, 0.74, 0.32);
const BEAM_H = 1.45;
const REACH = 1.6;            // metres, horizontal, from the player to the item
const FACING = 0.94;          // cos of the largest angle between the view and the orb that still offers the prompt (~20 deg)
const STORE = 'd1-artifacts-v1';

function radial(stops) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [o, s] of stops) r.addColorStop(o, s);
  g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
}
const dotTex = radial([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,240,200,0.8)'], [0.6, 'rgba(255,190,90,0.15)'], [1, 'rgba(255,170,60,0)']]);
const flareTex = radial([[0, 'rgba(255,230,170,0.9)'], [0.3, 'rgba(255,190,90,0.35)'], [1, 'rgba(255,150,50,0)']]);

const beamMat = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false, side: THREE.DoubleSide,
  uniforms: { uT: { value: 0 }, uA: { value: 1 }, uC: { value: GOLD.clone() } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `varying vec2 vUv; uniform float uT, uA; uniform vec3 uC;
    void main(){
      float x = (vUv.x - 0.5) * 2.0, y = vUv.y;
      float core = exp(-x * x * 90.0), halo = exp(-x * x * 7.0) * 0.18;
      float fade = smoothstep(1.0, 0.45, y) * smoothstep(0.0, 0.03, y);
      float shimmer = 0.82 + 0.18 * sin(y * 46.0 - uT * 5.0) * sin(y * 13.0 + uT * 1.7);
      vec3 c = mix(uC, vec3(1.0, 0.95, 0.85), core * 0.6) * (core * 3.2 + halo) * fade * shimmer * uA;
      gl_FragColor = vec4(c, 1.0);
    }`,
});

const sparkMat = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false,
  uniforms: { uT: { value: 0 }, uA: { value: 1 }, uBurst: { value: 0 }, uSize: { value: 300 }, uC: { value: GOLD.clone() } },
  vertexShader: `attribute vec4 seed; uniform float uT, uBurst, uSize; varying float vA;
    void main(){
      float life = fract(uT * (0.28 + 0.22 * seed.w) + seed.x);
      float ang = seed.y * 6.2832 + uT * (0.5 + seed.z) * (seed.w > 0.5 ? 1.0 : -1.0);
      float r = 0.025 + 0.09 * seed.z + uBurst * (0.25 + 0.5 * seed.w);
      vec3 p = vec3(cos(ang) * r, life * (0.18 + 0.4 * seed.w) + uBurst * seed.z * 0.4, sin(ang) * r);
      vA = sin(life * 3.1416) * (0.5 + 0.5 * seed.z);
      vec4 mv = modelViewMatrix * vec4(p, 1.0);
      gl_PointSize = uSize * (0.004 + 0.006 * seed.w) / -mv.z;
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: `uniform float uA; uniform vec3 uC; varying float vA;
    void main(){ vec2 d = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.0, length(d)); gl_FragColor = vec4(mix(uC, vec3(1.0), 0.4) * a * vA * uA * 2.2, 1.0); }`,
});

const ringMat = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false,
  uniforms: { uP: { value: 0 }, uA: { value: 1 }, uC: { value: GOLD.clone() } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `varying vec2 vUv; uniform float uP, uA; uniform vec3 uC;
    void main(){ float d = length(vUv - 0.5) * 2.0; float ring = exp(-pow((d - uP) * 14.0, 2.0)) * (1.0 - uP);
      float pool = exp(-d * d * 30.0) * 0.35; gl_FragColor = vec4(uC * (ring * 0.9 + pool) * uA, 1.0); }`,
});

// a small glowing sphere that hangs in the upper half of the beam: look at it (or tap it) to open the table's chat room
const orbMat = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false,
  uniforms: { uT: { value: 0 }, uA: { value: 1 }, uH: { value: 0 }, uC: { value: GOLD.clone() } },
  vertexShader: 'varying vec3 vN, vV, vP; void main(){ vP = position; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
  fragmentShader: `varying vec3 vN, vV, vP; uniform float uT, uA, uH; uniform vec3 uC;
    void main(){
      float f = 1.0 - max(dot(normalize(vN), normalize(vV)), 0.0);
      float swirl = 0.5 + 0.5 * sin(vP.y * 90.0 + uT * 2.4 + sin(vP.x * 70.0 + uT * 1.3) * 2.0);
      float core = pow(1.0 - f, 2.5);
      vec3 c = uC * (0.6 + 0.3 * swirl) * (1.0 + uH * 0.45) + vec3(1.0, 0.86, 0.6) * core * (0.3 + uH * 0.35) + uC * pow(f, 2.0) * 1.1;
      gl_FragColor = vec4(c * uA * 0.95, 1.0);
    }`,
});
// a numbered gold badge floating above the orb, so each table can be referred to by its digit
function badgeTex(n) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  g.beginPath(); g.arc(64, 64, 54, 0, Math.PI * 2); g.fillStyle = 'rgba(14,10,5,0.72)'; g.fill();
  g.lineWidth = 5; g.strokeStyle = 'rgba(232,194,122,0.95)'; g.stroke();
  g.fillStyle = '#f6dda0'; g.font = '600 70px Inter, Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(n), 64, 68);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
const ORB_Y = 0.86, ORB_R = 0.042;
class Marker {
  constructor(item, pos) {
    this.item = item; this.pos = pos; this.hover = 0; this.oy = item.orbY ?? ORB_Y;
    const g = this.group = new THREE.Group(); g.position.copy(pos); g.userData.noCapture = true;
    this.beam = new THREE.Mesh(new THREE.PlaneGeometry(0.11, BEAM_H).translate(0, BEAM_H / 2, 0), beamMat()); this.beam.renderOrder = 9;
    this.orb = new THREE.Mesh(new THREE.SphereGeometry(ORB_R, 32, 20), orbMat()); this.orb.position.y = this.oy; this.orb.renderOrder = 10;
    this.halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: dotTex, color: new THREE.Color(1.0, 0.68, 0.28), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    this.halo.scale.setScalar(0.3); this.halo.position.y = this.oy; this.halo.renderOrder = 9;
    this.flare = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, color: new THREE.Color(1.6, 1.2, 0.6), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    this.flare.scale.setScalar(0.22); this.flare.position.y = 0.01; this.flare.renderOrder = 9;
    const N = 30, s = new Float32Array(N * 4); for (let i = 0; i < s.length; i++) s[i] = Math.random();
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); pg.setAttribute('seed', new THREE.BufferAttribute(s, 4));
    this.sparks = new THREE.Points(pg, sparkMat()); this.sparks.frustumCulled = false; this.sparks.renderOrder = 9;
    this.ring = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.6).rotateX(-Math.PI / 2), ringMat()); this.ring.position.y = 0.004; this.ring.renderOrder = 8;
    g.add(this.beam, this.orb, this.halo, this.flare, this.sparks, this.ring);
    if (item.num != null && item.showNum) {      // numbers hidden: the beam alone marks a table (set "showNum": true to bring one back)
      this.badge = new THREE.Sprite(new THREE.SpriteMaterial({ map: badgeTex(item.num), transparent: true, depthWrite: false, fog: false, toneMapped: false }));
      this.badge.scale.setScalar(0.075); this.badge.position.y = this.oy + 0.15; this.badge.renderOrder = 11; g.add(this.badge);
    }
    for (const o of [g, ...g.children]) o.userData.noCapture = true;
    this.orbWorld = pos.clone(); this.orbWorld.y += this.oy;
  }
  update(t, dt, cam, px, hovered) {
    const p = this.group.position;
    this.beam.rotation.y = Math.atan2(cam.position.x - p.x, cam.position.z - p.z);   // cylindrical billboard
    const pulse = 0.85 + 0.15 * Math.sin(t * 2.1 + p.x * 3.0);
    this.hover += ((hovered ? 1 : 0) - this.hover) * (1 - Math.exp(-dt * 10));
    const bob = Math.sin(t * 1.6 + p.x * 2.0) * 0.012;
    this.orb.position.y = this.halo.position.y = this.oy + bob; if (this.badge) { this.badge.position.y = this.oy + 0.17 + bob; const dc = cam.position.distanceTo(this.orbWorld); this.badge.scale.setScalar(0.1 * Math.max(1, dc / 2.2)); } this.orbWorld.y = p.y + this.oy + bob;
    this.orb.scale.setScalar(1 + 0.06 * Math.sin(t * 3.1) + this.hover * 0.22);
    this.orb.material.uniforms.uT.value = t; this.orb.material.uniforms.uH.value = this.hover;
    this.halo.material.opacity = (0.45 + 0.15 * Math.sin(t * 3.1)) * (1 + this.hover * 0.4); this.halo.scale.setScalar(0.26 + this.hover * 0.1);
    this.beam.material.uniforms.uT.value = t; this.beam.material.uniforms.uA.value = pulse;
    this.flare.material.opacity = 0.55 * pulse;
    const su = this.sparks.material.uniforms; su.uT.value = t; su.uSize.value = px;
    this.ring.material.uniforms.uP.value = (t * 0.45 + p.z * 0.7) % 1;
  }
}

// something you can look at and open without a beam (the menu card on the counter): a soft glint that brightens when aimed at
class Hotspot {
  constructor(item, pos) {
    this.item = item; this.pos = pos; this.orbWorld = pos.clone(); this.hover = 0; this.hotspot = true;
    this.group = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, color: new THREE.Color(1.3, 0.95, 0.5), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    this.group.position.copy(pos); this.group.scale.setScalar(0.5); this.group.renderOrder = 9; this.group.userData.noCapture = true;
  }
  update(t, dt, cam, px, hovered) {
    this.hover += ((hovered ? 1 : 0) - this.hover) * (1 - Math.exp(-dt * 10));
    this.group.material.opacity = 0.12 + 0.06 * Math.sin(t * 2.3) + this.hover * 0.3;
  }
}
export class Artifacts {
  constructor({ scene, camera, B, sound, isTouch, base, onOpen, onClose }) {
    Object.assign(this, { scene, camera, B, sound, isTouch, base, onOpen, onClose });
    this.markers = []; this.sets = []; this.open = false; this.near = null; this.pingT = 0; this.pending = [];
    try { this.got = new Set(JSON.parse(localStorage.getItem(STORE) || '[]')); } catch { this.got = new Set(); }
    this.chat = new ChatWindow({ isTouch, base, sound, onOpen: () => onOpen?.('chat'), onClose: () => { onClose?.('chat'); this.flush(); } });
    this.buildUI();
  }
  async load() {
    const data = await (await fetch(this.base + 'artifacts.json', { cache: 'no-cache' })).json();
    this.sets = data.sets; this.endpoint = data.endpoint || null;
    for (const set of this.sets) for (const it of set.items) {
      it.set = set;
      const m = new Marker(it, this.B(it.x, it.y, it.z)); this.markers.push(m); this.scene.add(m.group);
    }
    for (const it of data.hotspots || []) { const m = new Hotspot(it, this.B(it.x, it.y, it.z)); this.markers.push(m); this.scene.add(m.group); }
    this.renderJournal();
  }
  // ---------------------------------------------------------------- per frame
  update(dt, t, me, playing) {
    const cam = this.camera, px = innerHeight * Math.min(devicePixelRatio, 2);
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion);
    let best = null, bestDot = -1, nearest = 1e9;
    for (const m of this.markers) {
      const d = Math.hypot(me.x - m.item.x, me.y - m.item.y); if (!m.hotspot) nearest = Math.min(nearest, d);
      if (!playing || d > (m.item.reach ?? REACH)) continue;
      const dot = m.orbWorld.clone().sub(cam.position).normalize().dot(fwd);
      const need = Math.min(m.item.facing ?? FACING, this.isTouch ? 0.9 : 1);
      if (dot > need && dot > bestDot) { bestDot = dot; best = m; }
    }
    for (const m of this.markers) m.update(t, dt, cam, px, m === best);
    this.near = best; this.showPrompt(best);
    // the faint shimmering ting you hear when one is close by
    this.pingT -= dt;
    if (playing && nearest < 4.5 && this.pingT <= 0) { this.pingT = 1.3 + Math.random() * 1.4; this.ping(1 - nearest / 4.5); }
  }
  showPrompt(m) {
    const el = this.prompt;
    if (!m) { el.classList.remove('show'); return; }
    const lbl = m.item.label || 'Open'; if (el.dataset.lbl !== lbl) { el.dataset.lbl = lbl; const t = el.querySelector('span, button'); if (t) t.textContent = lbl; }
    const v = m.orbWorld.clone().project(this.camera);
    if (v.z > 1) { el.classList.remove('show'); return; }
    const x = THREE.MathUtils.clamp((v.x * 0.5 + 0.5) * innerWidth, 60, innerWidth - 160), y = THREE.MathUtils.clamp((-v.y * 0.5 + 0.5) * innerHeight, 60, innerHeight - 60);
    el.style.transform = `translate(${x + 30}px, ${y - 14}px)`; el.classList.add('show');
  }
  // tap on the orb itself (touch screens)
  tapAt(cx, cy, me) {
    const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(cx / innerWidth * 2 - 1, -(cy / innerHeight) * 2 + 1), this.camera);
    let hit = null, hd = 1e9;
    for (const m of this.markers) {
      if (Math.hypot(me.x - m.item.x, me.y - m.item.y) > (m.item.reach ?? REACH) + 0.6) continue;
      const d = ray.ray.distanceSqToPoint(m.orbWorld); if (d < 0.12 * 0.12 && d < hd) { hd = d; hit = m; }
    }
    if (hit) { this.near = hit; return this.interact(); }
    return false;
  }
  // ---------------------------------------------------------------- touching the orb
  interact() {
    const m = this.near; if (!m || this.chat.isOpen) return false;
    this.prompt.classList.remove('show'); this.chime();
    this.openRoom(m.item);
    const it = m.item;
    if (!m.hotspot && !this.got.has(it.id)) {
      this.got.add(it.id); localStorage.setItem(STORE, JSON.stringify([...this.got]));
      const have = it.set.items.filter((i) => this.got.has(i.id)).length, all = it.set.items.length;
      this.pending.push(() => this.toast(it, have, all));
      if (have === all) this.pending.push(() => setTimeout(() => this.setComplete(it.set), 1600));
      this.renderJournal(it.id);
    }
    return true;
  }
  tryPickup() { return this.interact(); }
  openRoom(it) {
    const r = it.room || {};
    this.chat.open({ ...r, id: it.id, num: it.num, type: r.type || 'feed', title: r.title || it.name,
      subtitle: r.subtitle || (it.set ? `${it.set.name} · ${it.where}` : ''), kind: r.kind || 'Room' });
  }  flush() { const p = this.pending; this.pending = []; p.forEach((f, i) => setTimeout(f, 250 + i * 50)); }
  toast(it, have, all) {
    const c = document.createElement('div'); c.className = 'art-toast';
    c.innerHTML = `<div class="art-ico"></div><div><div class="art-kind">Artifact</div><div class="art-name"></div><div class="art-set"><span></span><b>${have}/${all}</b></div>${this.hinted ? '' : `<div class="art-tip">${this.isTouch ? 'Tap the journal to read it' : '<kbd>J</kbd> Journal'}</div>`}</div>`;
    c.querySelector('.art-name').textContent = it.name; c.querySelector('.art-set span').textContent = it.set.name;
    this.hinted = true; this.toasts.prepend(c);
    requestAnimationFrame(() => c.classList.add('in'));
    setTimeout(() => { c.classList.remove('in'); c.classList.add('out'); setTimeout(() => c.remove(), 700); }, 5200);
  }
  setComplete(set) {
    this.fanfare();
    for (const c of this.toasts.children) { c.classList.remove('in'); c.classList.add('out'); }
    const b = this.banner; b.querySelector('.ac-set').textContent = set.name; b.querySelector('.ac-reward').textContent = set.reward || '';
    b.classList.add('show'); clearTimeout(this.bT); this.bT = setTimeout(() => b.classList.remove('show'), 5200);
  }
  // ---------------------------------------------------------------- journal
  toggleJournal(force) {
    const o = force ?? !this.open; if (o === this.open) return; this.open = o;
    this.journal.classList.toggle('show', o); this.prompt.classList.remove('show');
    if (o) { this.renderJournal(this.sel); this.onOpen?.('journal'); } else this.onClose?.('journal');
  }
  renderJournal(selId) {
    if (!this.journal) return;
    const list = this.journal.querySelector('.aj-list'); list.innerHTML = '';
    const found = [];
    for (const set of this.sets) {
      const have = set.items.filter((i) => this.got.has(i.id)).length;
      const h = document.createElement('div'); h.className = 'aj-set' + (have === set.items.length ? ' done' : '');
      h.innerHTML = '<span></span><b></b>'; h.querySelector('span').textContent = set.name; h.querySelector('b').textContent = `${have}/${set.items.length}`; list.append(h);
      for (const it of set.items) {
        const g = this.got.has(it.id); if (g) found.push(it);
        const r = document.createElement('button'); r.className = 'aj-item' + (g ? '' : ' locked'); r.textContent = g ? it.name : '? ? ?';
        r.onclick = () => this.renderJournal(it.id); r.dataset.id = it.id; list.append(r);
      }
    }
    const sel = [...this.sets.flatMap((s) => s.items)].find((i) => i.id === selId) || found[found.length - 1] || this.sets[0]?.items[0];
    this.sel = sel?.id;
    for (const r of list.querySelectorAll('.aj-item')) r.classList.toggle('sel', r.dataset.id === this.sel);
    const d = this.journal.querySelector('.aj-detail');
    if (!sel) { d.innerHTML = ''; return; }
    const g = this.got.has(sel.id);
    d.innerHTML = '<div class="aj-kind">Artifact</div><h3></h3><div class="aj-where"></div><div class="aj-rule"></div><p></p>';
    d.querySelector('h3').textContent = g ? sel.name : 'Undiscovered';
    d.querySelector('.aj-where').textContent = g ? `${sel.set.name} · ${sel.where}` : `${sel.set.name}`;
    d.querySelector('p').textContent = g ? sel.lore : 'Follow the golden light. It is somewhere in District One.';
    if (g) { const b = document.createElement('button'); b.className = 'aj-open'; b.textContent = 'Open chat room'; b.onclick = () => { this.toggleJournal(false); setTimeout(() => this.openRoom(sel), 60); }; d.append(b); }
  }
  buildUI() {
    const P = this.prompt = document.createElement('div'); P.id = 'artPrompt';
    P.innerHTML = this.isTouch ? '<button>Open</button>' : '<kbd>E</kbd><span>Open</span>';
    if (this.isTouch) P.querySelector('button').addEventListener('touchstart', (e) => { e.stopPropagation(); this.interact(); }, { passive: true });
    this.toasts = document.createElement('div'); this.toasts.id = 'artToasts';
    const B = this.banner = document.createElement('div'); B.id = 'artBanner';
    B.innerHTML = '<div class="ac-rule"></div><div class="ac-title">Set Complete</div><div class="ac-set"></div><div class="ac-reward"></div><div class="ac-rule"></div>';
    const J = this.journal = document.createElement('div'); J.id = 'artJournal';
    J.innerHTML = `<div class="aj-panel"><header><span>Journal</span><em>Artifacts</em><button class="aj-x" aria-label="Close">${this.isTouch ? '✕' : '<kbd>J</kbd> Close'}</button></header><div class="aj-body"><div class="aj-list"></div><div class="aj-detail"></div></div></div>`;
    J.querySelector('.aj-x').onclick = () => this.toggleJournal(false);
    const jb = this.jbtn = document.createElement('button'); jb.id = 'artJBtn'; jb.setAttribute('aria-label', 'Journal'); jb.onclick = () => this.toggleJournal();
    document.body.append(P, this.toasts, B, J, jb);
  }
  // ---------------------------------------------------------------- sound
  tone(freq, when, dur, gain, type = 'sine', pan = 0) {
    const ctx = this.sound?.ctx; if (!ctx) return;
    const o = ctx.createOscillator(), g = ctx.createGain(), p = ctx.createStereoPanner(); o.type = type; o.frequency.value = freq; p.pan.value = pan;
    g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(gain, when + 0.006); g.gain.exponentialRampToValueAtTime(0.0001, when + dur);
    o.connect(g).connect(p).connect(this.sound.master); o.start(when); o.stop(when + dur + 0.05);
  }
  noise(when, dur, gain, freq) {
    const ctx = this.sound?.ctx; if (!ctx) return;
    const b = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * dur), ctx.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 2;
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = b; f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = 0.8; g.gain.value = gain;
    s.connect(f).connect(g).connect(this.sound.master); s.start(when);
  }
  ping(k) {
    const ctx = this.sound?.ctx; if (!ctx) return; const t = ctx.currentTime;
    const f = 2400 + Math.random() * 1400; this.tone(f, t, 0.7, 0.012 + 0.03 * k * k, 'sine', Math.random() * 0.6 - 0.3); this.tone(f * 1.5, t + 0.07, 0.5, 0.006 + 0.012 * k * k);
  }
  chime() {
    const ctx = this.sound?.ctx; if (!ctx) return; const t = ctx.currentTime + 0.02;
    this.tone(98, t, 0.35, 0.22, 'sine'); this.noise(t, 0.25, 0.08, 900);                  // soft weight of the grab
    [1046.5, 1318.5, 1568, 2093, 2637].forEach((f, i) => { this.tone(f, t + 0.05 + i * 0.055, 1.6 - i * 0.15, 0.06, 'sine', (i - 2) * 0.15); this.tone(f * 2.01, t + 0.05 + i * 0.055, 0.5, 0.012, 'triangle'); });
    this.noise(t + 0.08, 0.9, 0.05, 7000);                                                    // shimmer tail
  }
  fanfare() {
    const ctx = this.sound?.ctx; if (!ctx) return; const t = ctx.currentTime + 0.02;
    [[261.6, 0], [329.6, 0.1], [392, 0.2], [523.3, 0.32], [659.3, 0.44], [784, 0.56], [1046.5, 0.7]].forEach(([f, w]) => { this.tone(f, t + w, 2.6, 0.05, 'triangle'); this.tone(f * 2, t + w, 1.4, 0.015); });
    this.tone(65.4, t, 2.8, 0.18); this.noise(t + 0.6, 1.6, 0.04, 6500);
  }
}
