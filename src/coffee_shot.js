// The coffee moment: a close-up, studio-lit iced Americano pour, built in 3D.
// Espresso streams into District One's own clear cup of ice water and blooms into amber clouds that sink and fill the glass.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}


// ---------------------------------------------------------------- District One's clear iced cup (from their Instagram @distr1ct.one)
// A 16 oz PET tumbler: smooth taper, rolled rim, white print: the "district one" logo on the front,
// "life happens, / coffee helps :)" on the back (seen reversed through the drink), "@distr1ct.one" on the side.
export const CUP = { H: 0.135, RB: 0.0305, RT: 0.0475, LIQ: 0.112 };
export const cupR = (y) => CUP.RB + (CUP.RT - CUP.RB) * (y / CUP.H);

// condensation: a height field of droplets turned into a normal map
function dropletNormals(n = 512) {
  const h = new Float32Array(n * n);
  const drop = (cx, cy, r, k) => { for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) { const d = (x * x + y * y) / (r * r); if (d < 1) { const X = ((cx + x) % n + n) % n, Y = ((cy + y) % n + n) % n; h[Y * n + X] = Math.max(h[Y * n + X], k * Math.sqrt(1 - d)); } } };
  for (let i = 0; i < 2600; i++) drop(Math.random() * n | 0, Math.random() * n | 0, 1 + Math.random() * 2.2 | 0, 0.6 + Math.random() * 0.4);   // fine mist
  for (let i = 0; i < 160; i++) drop(Math.random() * n | 0, Math.random() * n | 0, 3 + Math.random() * 5 | 0, 1);                           // beads
  for (let i = 0; i < 14; i++) { let x = Math.random() * n | 0; const y0 = Math.random() * n | 0, len = 30 + Math.random() * 90; for (let t = 0; t < len; t++) { x += Math.random() < 0.15 ? (Math.random() < 0.5 ? -1 : 1) : 0; drop(x, y0 + t, 2 + (t > len - 6 ? 2 : 0), 0.9); } }   // runs
  const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const im = g.createImageData(n, n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const dx = (h[y * n + (x + 1) % n] - h[y * n + (x - 1 + n) % n]) * 2.5, dy = (h[((y + 1) % n) * n + x] - h[((y - 1 + n) % n) * n + x]) * 2.5;
    const l = Math.hypot(dx, dy, 1), k = (y * n + x) * 4;
    im.data[k] = (-dx / l * 0.5 + 0.5) * 255; im.data[k + 1] = (dy / l * 0.5 + 0.5) * 255; im.data[k + 2] = (1 / l * 0.5 + 0.5) * 255; im.data[k + 3] = 255;
  }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(4, 1.6); return t;
}

// the printed artwork, wrapped once round the cup (u = 0.5 faces the camera)
function printTexture() {
  const c = document.createElement('canvas'); c.width = 2048; c.height = 512; const g = c.getContext('2d');
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const draw = (logo) => {
    g.clearRect(0, 0, 2048, 512); g.fillStyle = '#f6f3ec'; g.textAlign = 'center';
    if (logo) {   // front: the real logo, recoloured to white ink
      const w = 330, hh = w * logo.height / logo.width, x = 1024 - w / 2, y = 250 - hh / 2;
      const o = document.createElement('canvas'); o.width = logo.width; o.height = logo.height; const og = o.getContext('2d');
      og.drawImage(logo, 0, 0); og.globalCompositeOperation = 'source-in'; og.fillStyle = '#f6f3ec'; og.fillRect(0, 0, o.width, o.height);
      g.drawImage(o, x, y, w, hh);
    }
    // back (it straddles the seam, so draw it at both ends): the line from their cups and tees
    for (const cx of [0, 2048]) {
      g.font = "400 62px 'Instrument Serif', Georgia, serif"; g.fillText('life happens,', cx, 230);
      g.font = "italic 400 62px 'Instrument Serif', Georgia, serif"; g.fillText('coffee helps :)', cx + 20, 300);
    }
    // side: the handle, printed small and vertical
    g.save(); g.translate(1536, 262); g.rotate(-Math.PI / 2); g.font = "500 26px Inter, Arial, sans-serif"; g.fillText('@distr1ct.one', 0, 9); g.restore();
    tex.needsUpdate = true;
  };
  draw(null);
  const img = new Image(); img.onload = () => (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => draw(img)); img.src = import.meta.env.BASE_URL + 'ui/logo.png';
  return tex;
}

export function makeCup({ withPrint = true } = {}) {
  const { H, RB, RT } = CUP, g = new THREE.Group(), th = 0.0007;
  // wall profile, inner surface then outer surface; a stacked base ring like a real PET cup
  const prof = [V(0, 0.0032), V(RB - 0.005, 0.0032), V(RB - th - 0.0005, 0.0055)];
  for (let i = 1; i <= 24; i++) { const y = 0.0055 + (H - 0.0055) * i / 24; prof.push(V(cupR(y) - th, y)); }
  for (let i = 24; i >= 1; i--) { const y = 0.0055 + (H - 0.0055) * i / 24; prof.push(V(cupR(y), y)); }
  prof.push(V(RB + 0.0002, 0.004), V(RB - 0.0015, 0.0), V(RB - 0.006, 0.0), V(RB - 0.007, 0.0022), V(0, 0.0026));
  const mat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, transmission: 1, thickness: 0.0012, ior: 1.57, specularIntensity: 1,
    envMapIntensity: 1.4, normalMap: dropletNormals(), normalScale: new THREE.Vector2(0.55, 0.55), transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const wall = new THREE.Mesh(new THREE.LatheGeometry(prof, 72), mat); wall.renderOrder = 3; g.add(wall);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(RT + 0.0006, 0.0013, 10, 72), mat); rim.rotation.x = Math.PI / 2; rim.position.y = H; rim.renderOrder = 3; g.add(rim);
  if (withPrint) {
    const map = printTexture(), y0 = 0.018, y1 = 0.122;
    const band = (side, ro) => { const m = new THREE.Mesh(new THREE.LatheGeometry([V(cupR(y0) + 0.0003, y0), V(cupR(y1) + 0.0003, y1)], 72, Math.PI),
      new THREE.MeshStandardMaterial({ map, transparent: true, alphaTest: 0.02, roughness: 0.45, depthWrite: false, side })); m.renderOrder = ro; g.add(m); };
    band(THREE.BackSide, 2);    // the far side's print, reversed, behind the drink
    band(THREE.FrontSide, 6);   // the near side, on top of everything
  }
  g.traverse((o) => { o.userData.noCapture = true; });
  return g;
}

// irregular ice: rounded cubes pushed around by noise so no two are alike
function iceGeometry(s) {
  const geo = new RoundedBoxGeometry(s, s * (0.82 + Math.random() * 0.2), s * (0.9 + Math.random() * 0.15), 3, s * 0.18);
  const p = geo.attributes.position, a = Math.random() * 10;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + 0.07 * Math.sin(x * 170 + a) * Math.cos(z * 150 + a * 2) + 0.05 * Math.sin(y * 210 + a); p.setXYZ(i, x * k, y * k, z * k); }
  geo.computeVertexNormals(); return geo;
}

// ---------------------------------------------------------------- volumetric espresso cloud (ray-marched inside the glass)
const plumeVS = /* glsl */`
  varying vec3 vObj;
  void main() { vObj = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const plumeFS = /* glsl */`
  uniform float uT;       // 0..1 pour progress
  uniform float uTime;
  uniform vec3 uCamObj;   // camera in object space
  uniform float uR, uRb, uH;
  varying vec3 vObj;
  // compact 3D value noise + fbm
  float h31(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float vnoise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * vnoise(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
  float density(vec3 p) {
    float y = p.y / uH;                         // 0 bottom .. 1 surface
    float r = length(p.xz) / mix(uRb, uR, clamp(p.y / uH, 0.0, 1.0));
    if (r > 1.0 || y < 0.0 || y > 1.0) return 0.0;
    float T = uT;
    // the plume front sinks from the surface; espresso is denser than the iced water
    float front = 1.0 - T * 1.35;
    float below = smoothstep(front - 0.08, front + 0.06, y);
    // swirling clouds: domain warped noise advected downward
    vec3 q = vec3(p.x / uR * 2.2, y * 3.4 + uTime * 0.55, p.z / uR * 2.2);
    vec3 w = vec3(fbm(q + vec3(0.0, uTime * 0.25, 0.0)), fbm(q + vec3(5.2, 1.3, uTime * 0.2)), fbm(q + vec3(2.1, 7.4, 0.0)));
    float n = fbm(q * 1.15 + w * 3.0 - vec3(0.0, uTime * 0.7, 0.0));
    float spread = mix(0.18, 1.0, smoothstep(0.25, 1.0, T));          // starts as a column under the stream, then spreads
    float column = exp(-r * r / (0.05 + spread * spread * 0.9));
    float cloud = smoothstep(0.52 - T * 0.2, 0.7 - T * 0.12, n) * column;
    // everything settles to a deep amber body, darker toward the bottom
    float settled = smoothstep(0.55, 1.0, T) * (0.22 + 0.75 * pow(1.0 - y, 1.6)) * (0.7 + 0.3 * smoothstep(0.3, 0.75, n));
    float edges = smoothstep(1.0, 0.9, r) * smoothstep(0.0, 0.02, y) * smoothstep(1.0, 0.985, y);
    return below * (cloud * (1.5 + 2.0 * T) * (1.0 - 0.5 * smoothstep(0.7, 1.0, T)) + settled * 0.5) * edges;
  }
  void main() {
    vec3 ro = uCamObj, rd = normalize(vObj - uCamObj);
    // ray / cylinder (x^2+z^2=R^2) entry & exit
    float a = dot(rd.xz, rd.xz), b = 2.0 * dot(ro.xz, rd.xz), c = dot(ro.xz, ro.xz) - uR * uR, disc = b * b - 4.0 * a * c;
    if (disc < 0.0) discard;
    float s = sqrt(disc), t0 = max((-b - s) / (2.0 * a), 0.0), t1 = (-b + s) / (2.0 * a);
    const int N = 56; float dt = (t1 - t0) / float(N);
    float tau = 0.0, glowAcc = 0.0;
    float jitter = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    for (int i = 0; i < N; i++) {
      vec3 p = ro + rd * (t0 + (float(i) + jitter) * dt);
      float d = density(p);
      if (d > 0.001) {
        float od = d * dt * 120.0;
        // light from behind reaches thin espresso first: wispy edges glow amber, cores stay dark
        glowAcc += od * exp(-tau * 1.6);
        tau += od;
        if (tau > 6.0) break;
      }
    }
    float alpha = 1.0 - exp(-tau);
    vec3 amber = vec3(0.95, 0.38, 0.05), dark = vec3(0.05, 0.018, 0.006);
    vec3 col = mix(amber * 1.5, dark, smoothstep(0.25, 1.9, tau)) * alpha + amber * glowAcc * 0.18 * exp(-tau * 0.6);
    float trans = exp(-tau);
    gl_FragColor = vec4(col, 1.0 - trans);
  }`;

export class CoffeeShot {
  constructor(renderer) {
    const scene = this.scene = new THREE.Scene();
    scene.background = new THREE.Color(0x040302);
    scene.fog = new THREE.Fog(0x040302, 0.6, 2.2);
    const cam = this.camera = new THREE.PerspectiveCamera(24, 1, 0.01, 10);
    // ---- machine front: brushed steel, black control panel, green standby light
    const steel = new THREE.MeshStandardMaterial({ color: 0xc9c9cc, metalness: 0.85, roughness: 0.32,
      roughnessMap: canvasTex(256, 256, (g, w, h) => { for (let i = 0; i < 2400; i++) { g.fillStyle = `rgba(${120 + Math.random() * 120 | 0},0,0,0.08)`; g.fillRect(0, Math.random() * h, w, 1); } }, false) });
    const blackGloss = new THREE.MeshStandardMaterial({ color: 0x050505, metalness: 0.3, roughness: 0.12 });
    const chrome = new THREE.MeshStandardMaterial({ color: 0x222224, metalness: 1, roughness: 0.12 });
    const panelTex = canvasTex(1024, 360, (g, w, h) => {
      g.fillStyle = '#0b0b0c'; g.fillRect(0, 0, w, h);
      const cup = (x, y, n) => { g.strokeStyle = '#d9d6d0'; g.lineWidth = 6; for (let k = 0; k < n; k++) { const yy = y + k * 34; g.beginPath(); g.moveTo(x, yy); g.lineTo(x + 10, yy + 40); g.lineTo(x + 60, yy + 40); g.lineTo(x + 70, yy); g.stroke(); g.beginPath(); g.arc(x + 76, yy + 16, 12, -1.2, 1.2); g.stroke(); } };
      g.fillStyle = '#1b1b1d'; for (let i = 0; i < 5; i++) { const x = 130 + i * 160; g.fillRect(x - 20, 110, 130, 140); }
      cup(150, 150, 1); cup(310, 150, 1); cup(470, 130, 2); cup(630, 130, 2);
      g.strokeStyle = '#c33'; g.lineWidth = 6; g.beginPath(); for (let a = 0; a < 20; a += 0.2) g.lineTo(830 + Math.cos(a) * a * 2.6, 180 + Math.sin(a) * a * 2.6); g.stroke();
    });
    const panelEm = panelTex.clone(); panelEm.needsUpdate = true;
    const panelMat = new THREE.MeshStandardMaterial({ map: panelTex, emissiveMap: panelEm, emissive: 0x404040, roughness: 0.25, metalness: 0.2 });
    const front = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.30, 0.04), steel); front.position.set(0, 0.36, -0.06); scene.add(front);
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 0.09), panelMat); panel.position.set(0.035, 0.41, -0.039); scene.add(panel);
    const led = new THREE.Mesh(new THREE.SphereGeometry(0.0028, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.2, 4, 0.6) })); led.position.set(0.035, 0.458, -0.037); scene.add(led);
    const btnTex = canvasTex(256, 256, (g) => { g.fillStyle = '#e9e6e0'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#333'; g.lineWidth = 10; g.beginPath(); g.moveTo(128, 70); g.lineTo(128, 140); g.stroke(); g.beginPath(); g.arc(128, 165, 40, 0.3, Math.PI * 2 - 0.3); g.stroke(); });
    const btn = new THREE.Mesh(new RoundedBoxGeometry(0.03, 0.03, 0.012, 2, 0.003), [steel, steel, steel, steel, new THREE.MeshStandardMaterial({ map: btnTex, roughness: 0.4 }), steel]);
    btn.position.set(-0.075, 0.33, -0.036); scene.add(btn);
    const lab = new THREE.Mesh(new THREE.PlaneGeometry(0.045, 0.011), new THREE.MeshStandardMaterial({ map: canvasTex(256, 64, (g) => { g.fillStyle = '#0d0d0d'; g.fillRect(0, 0, 256, 64); g.strokeStyle = '#bbb'; g.lineWidth = 4; g.strokeRect(4, 4, 248, 56); g.fillStyle = '#ddd'; g.font = 'bold 30px Inter, Arial'; g.textAlign = 'center'; g.fillText('HOT WATER', 128, 44); }), roughness: 0.4 }));
    lab.position.set(-0.03, 0.338, -0.039); scene.add(lab);
    const gauge = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.01, 40), chrome); gauge.rotation.x = Math.PI / 2; gauge.position.set(-0.19, 0.39, -0.035); scene.add(gauge);
    // ---- group head, shower screen, portafilter
    const head = new THREE.Group(); scene.add(head); head.position.set(0, 0.2, 0.0);
    const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.055, 0.02, 48), blackGloss); ring.position.y = 0.012; head.add(ring);
    const ring2 = new THREE.Mesh(new THREE.TorusGeometry(0.056, 0.004, 10, 48), chrome); ring2.rotation.x = Math.PI / 2; ring2.position.y = 0.002; head.add(ring2);
    const basket = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.034, 0.03, 40), blackGloss); basket.position.y = -0.017; head.add(basket);
    const spout = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.003, 0.012, 12), chrome); spout.position.y = -0.037; head.add(spout);
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.016, 0.13, 20), blackGloss); handle.rotation.z = Math.PI / 2 + 0.25; handle.rotation.y = -0.6; handle.position.set(0.085, -0.03, 0.05); head.add(handle);
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.05, 12), chrome); neck.rotation.z = Math.PI / 2; neck.rotation.y = -0.6; neck.position.set(0.035, -0.012, 0.022); head.add(neck);
    const under = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.012, 0.18), blackGloss); under.position.set(0, 0.214, 0.03); scene.add(under);
    // ---- drip tray grill
    const tray = new THREE.Group(); scene.add(tray);
    const base = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.02, 0.2), blackGloss); base.position.set(0, -0.012, 0.03); tray.add(base);
    for (let i = 0; i < 14; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.006, 0.006), chrome); s.position.set(0, 0.0005, -0.06 + i * 0.013); tray.add(s); }
    const backWall = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.22), new THREE.MeshStandardMaterial({ color: 0x5a5652, roughness: 0.6, metalness: 0.2 })); backWall.position.set(0, 0.1, -0.08); scene.add(backWall);
    // ---- District One's clear cup, iced water, ice
    const { LIQ } = CUP, GH = LIQ;
    const cup = makeCup(); scene.add(cup);
    const waterMat = new THREE.MeshPhysicalMaterial({ color: 0xf4f8fa, roughness: 0.04, transmission: 1, thickness: 0.07, ior: 1.33, transparent: true, depthWrite: false });
    const water = new THREE.Mesh(new THREE.CylinderGeometry(cupR(0.0035 + LIQ) - 0.0009, cupR(0.006) - 0.0009, LIQ, 72, 1, false), waterMat);
    water.position.y = 0.0035 + LIQ / 2; water.renderOrder = 1; scene.add(water);
    const iceMat = new THREE.MeshPhysicalMaterial({ color: 0x6f8189, roughness: 0.03, transmission: 0, opacity: 0.16, envMapIntensity: 1.1, specularIntensity: 1, transparent: true, depthWrite: false,
      clearcoat: 1, clearcoatRoughness: 0.05, normalMap: dropletNormals(256), normalScale: new THREE.Vector2(0.25, 0.25) });
    this.ice = [];
    const slots = [[0.032, 0, 0.0], [0.05, 1.3, 0.014], [0.05, 3.4, 0.015], [0.05, 5.3, 0.013], [0.074, 0.4, 0.017], [0.076, 2.5, 0.018], [0.078, 4.6, 0.016], [0.1, 1.5, 0.02], [0.102, 3.7, 0.019], [0.1, 5.9, 0.012]];
    for (const [y, a, r] of slots) {
      const sz = 0.021 + Math.random() * 0.006, m = new THREE.Mesh(iceGeometry(sz), iceMat);
      m.position.set(Math.cos(a) * r, y + (Math.random() - 0.5) * 0.004, Math.sin(a) * r); m.rotation.set(Math.random() * 3, Math.random() * 3, Math.random() * 3);
      m.renderOrder = 5; scene.add(m); this.ice.push(m);   // drawn over the coffee, faint: ice seen through the drink
    }
    // the volumetric espresso, bounded by the cup's taper
    this.plumeU = { uT: { value: 0 }, uTime: { value: 0 }, uCamObj: { value: V() }, uR: { value: cupR(LIQ) - 0.0015 }, uRb: { value: cupR(0.006) - 0.0015 }, uH: { value: LIQ } };
    const plume = this.plume = new THREE.Mesh(new THREE.CylinderGeometry(cupR(LIQ) - 0.001, cupR(0.006) - 0.001, LIQ, 48, 1, true),
      new THREE.ShaderMaterial({ uniforms: this.plumeU, vertexShader: plumeVS, fragmentShader: plumeFS, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    plume.geometry.translate(0, LIQ / 2, 0); plume.position.y = 0.0035; plume.renderOrder = 4; scene.add(plume);
    // crema: the espresso that stays on top of the iced water, a tan foam that gathers as the shot lands
    const cremaTex = canvasTex(512, 512, (g2, w, h) => {
      const r = g2.createRadialGradient(256, 256, 20, 256, 256, 256); r.addColorStop(0, '#8a4f1e'); r.addColorStop(0.55, '#b9773a'); r.addColorStop(0.9, '#c98b4b'); r.addColorStop(1, '#6b3812');
      g2.fillStyle = r; g2.fillRect(0, 0, w, h);
      for (let i = 0; i < 900; i++) { const x = Math.random() * w, y = Math.random() * h, rr = Math.random() * 4 + 0.5; g2.fillStyle = `rgba(${Math.random() < 0.5 ? '235,190,140' : '70,32,10'},${0.15 + Math.random() * 0.3})`; g2.beginPath(); g2.arc(x, y, rr, 0, 7); g2.fill(); }
    });
    this.crema = new THREE.Mesh(new THREE.CircleGeometry(cupR(0.0035 + LIQ) - 0.0012, 72), new THREE.MeshStandardMaterial({ map: cremaTex, roughness: 0.55, transparent: true, opacity: 0, depthWrite: false }));
    this.crema.rotation.x = -Math.PI / 2; this.crema.position.y = 0.0035 + LIQ + 0.0004; this.crema.renderOrder = 5; scene.add(this.crema);
    // the espresso stream: thin, honey-brown with the tiger striping of a fresh shot
    const stripes = canvasTex(64, 256, (g2, w, h) => { for (let y = 0; y < h; y++) { const k = 0.5 + 0.5 * Math.sin(y * 0.19) * Math.sin(y * 0.047 + 1); g2.fillStyle = `rgb(${90 + k * 110 | 0},${36 + k * 50 | 0},${10 + k * 12 | 0})`; g2.fillRect(0, y, w, 1); } });
    stripes.wrapS = stripes.wrapT = THREE.RepeatWrapping; stripes.repeat.set(1, 5); this.stripes = stripes;
    const streamMat = new THREE.MeshPhysicalMaterial({ map: stripes, roughness: 0.12, clearcoat: 1, emissive: 0x4a1c04, emissiveIntensity: 0.5, transparent: true, opacity: 0.96 });
    const stream = this.stream = new THREE.Mesh(new THREE.CylinderGeometry(0.0015, 0.0011, 1, 14, 12), streamMat);
    scene.add(stream); stream.visible = false;
    this.streamBase = stream.geometry.attributes.position.array.slice();
    // ---- light: cool white under the group head, warm back light through the glass, soft fill
    const top = new THREE.SpotLight(0xf2f4ff, 0.22, 1.2, 0.75, 0.7, 2); top.position.set(0, 0.205, 0.02); top.target.position.set(0, 0, 0); scene.add(top, top.target);
    const back = new THREE.PointLight(0xffe2bd, 0.11, 1.0, 2); back.position.set(0.02, 0.09, -0.075); scene.add(back);
    const rim = new THREE.SpotLight(0xffe7cf, 0.35, 2, 0.5, 0.8, 2); rim.position.set(-0.35, 0.3, 0.25); rim.target.position.set(0, 0.08, 0); scene.add(rim, rim.target);
    const fill = new THREE.HemisphereLight(0x8890a0, 0x120c08, 0.12); scene.add(fill);
    const key = new THREE.SpotLight(0xfff4e8, 0.5, 3, 0.55, 0.9, 2); key.position.set(0.15, 0.5, 0.9); key.target.position.set(0, 0.36, 0); scene.add(key, key.target);
    // reflections for the glass and steel
    const pm = new THREE.PMREMGenerator(renderer);
    const envScene = new THREE.Scene(); envScene.background = new THREE.Color(0x0a0908);
    const box = (c, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); envScene.add(m); };
    box(new THREE.Color(3, 3, 3.2), 0, 2, 0, 1.2, 1.2); box(new THREE.Color(2.2, 1.6, 1.1), -2, 0.6, 1.5, 1.4, 0.8); box(new THREE.Color(0.6, 0.6, 0.65), 2, 0.3, 1, 1, 1);
    scene.environment = pm.fromScene(envScene, 0.02).texture;
    this.GH = GH; this.t = 0; this.done = false;
  }

  // progress through the 10.5 s shot; returns true when finished
  update(dt, aspect) {
    this.t += dt; const t = this.t;
    const pour0 = 2.0, pour1 = 9.0;                                  // stream runs between these times
    const T = THREE.MathUtils.clamp((t - pour0) / (pour1 - pour0 + 0.8), 0, 1);
    const ease = T * T * (3 - 2 * T);
    this.plumeU.uT.value = ease; this.plumeU.uTime.value = t;
    // stream: from the spout to the surface while pouring, thinning out at the end
    const on = t > pour0 && t < pour1;
    this.stream.visible = on;
    if (on) {
      const top = 0.161, bot = 0.0035 + CUP.LIQ, len = top - bot;
      const w = THREE.MathUtils.smoothstep(t, pour0, pour0 + 0.25) * (1 - THREE.MathUtils.smoothstep(t, pour1 - 0.9, pour1));
      this.stream.scale.set(0.3 + w * 0.7, len, 0.3 + w * 0.7);
      this.stream.position.y = bot + len / 2;
      // a real stream necks and sways slightly as it falls
      const p = this.stream.geometry.attributes.position, b = this.streamBase;
      for (let i = 0; i < p.count; i++) { const y = b[i * 3 + 1], k = 1 + 0.18 * Math.sin(y * 40 - t * 30); p.setXYZ(i, b[i * 3] * k + Math.sin(t * 7 + y * 6) * 0.0004 * (0.5 - y), y, b[i * 3 + 2] * k); }
      p.needsUpdate = true;
      this.stripes.offset.y += dt * 2.2;
    }
    this.crema.material.opacity = 0.92 * THREE.MathUtils.smoothstep(T, 0.15, 0.85);
    this.crema.rotation.z += dt * 0.08 * (1 - T);
    for (const [i, m] of this.ice.entries()) { m.position.y += Math.sin(t * 1.3 + i) * 0.000015; m.rotation.y += dt * 0.02 * (i % 2 ? 1 : -1); }
    // camera: a slow push in, framed tall like the reel, with a hint of handheld drift
    const c = this.camera; c.aspect = aspect; c.fov = aspect < 1 ? 30 : 22; c.updateProjectionMatrix();
    const k = Math.min(1, t / 10.5), z = (aspect < 1 ? 0.78 : 0.92) - 0.1 * (k * k * (3 - 2 * k));
    c.position.set(0.004 + Math.sin(t * 0.7) * 0.002, 0.1 + Math.sin(t * 0.9) * 0.0015, z);
    c.lookAt(0, aspect < 1 ? 0.075 : 0.07, 0);
    c.updateMatrixWorld();
    this.plumeU.uCamObj.value.copy(c.position).applyMatrix4(this.plume.matrixWorld.clone().invert());
    return t > 10.5;
  }
  reset() { this.t = 0; }
}

// a finished iced Americano, in the District One cup with its lid, left on the bar afterwards
export function finishedGlass() {
  const g = makeCup(), { LIQ, H } = CUP;
  const coffee = new THREE.Mesh(new THREE.CylinderGeometry(cupR(LIQ) - 0.0012, cupR(0.006) - 0.0012, LIQ, 48),
    new THREE.MeshStandardMaterial({ color: 0x3a1404, roughness: 0.12, emissive: 0x3a1203, emissiveIntensity: 0.9, transparent: true, opacity: 0.93, depthWrite: false }));
  coffee.position.y = 0.0035 + LIQ / 2; coffee.renderOrder = 1; g.add(coffee);
  // the clear lid with its raised sip opening
  const lidMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.08, transmission: 1, thickness: 0.001, ior: 1.5, transparent: true, depthWrite: false });
  const lid = new THREE.Mesh(new THREE.LatheGeometry([V(0, 0.006), V(0.03, 0.006), V(0.036, 0.004), V(CUP.RT - 0.001, 0.0035), V(CUP.RT + 0.002, 0.002), V(CUP.RT + 0.0025, -0.003), V(CUP.RT + 0.001, -0.003)], 72), lidMat);
  lid.position.y = H; lid.renderOrder = 4; g.add(lid);
  const sip = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.006, 0.007), lidMat); sip.position.set(0, H + 0.009, CUP.RT - 0.016); sip.renderOrder = 4; g.add(sip);
  g.traverse((o) => { o.userData.noCapture = true; }); return g;
}
