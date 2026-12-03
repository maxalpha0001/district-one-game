import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, VignetteEffect, NoiseEffect, SMAAEffect, Effect, BlendFunction } from 'postprocessing';
import { MENU, BARISTA_LINE, BARISTA_WORDS, MAPS_URL, MAPS_EMBED } from './content.js';

// ------------------------------------------------------------------ setup
const isTouch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
if (isTouch) document.body.classList.add('touch');
const $ = (id) => document.getElementById(id);
const canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
const DPR_MAX = Math.min(window.devicePixelRatio, isTouch ? 1.25 : 2);
let dpr = Math.min(DPR_MAX, isTouch ? 1.1 : 1.5);
const maxAniso = renderer.capabilities.getMaxAnisotropy();
renderer.setPixelRatio(dpr);
renderer.setSize(innerWidth, innerHeight);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x05070c);
const camera = new THREE.PerspectiveCamera(isTouch ? 72 : 70, innerWidth / innerHeight, 0.03, 120);
scene.add(camera);

// Blender (x right, y forward into the cafe, z up) -> three (x, y up, z = -y)
const B = (x, y, z = 0) => new THREE.Vector3(x, z, -y);
const WL = -2.04, WR = 1.92, YF = -3.10, YB = 8.04, TY = -5.90, TZ = -0.40, PZ = -0.72, RZ = -0.80;

// ------------------------------------------------------------------ post processing
class GradeEffect extends Effect {
  constructor() {
    super('Grade', /* glsl */`
      uniform float exposure; uniform vec3 wb; uniform float sat; uniform float lift;
      void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
        vec3 c = inputColor.rgb * exposure * wb;
        float l = dot(c, vec3(.2126, .7152, .0722));
        c = mix(vec3(l), c, sat) + lift;
        outputColor = vec4(c, inputColor.a);
      }`, { uniforms: new Map([['exposure', new THREE.Uniform(1.0)], ['wb', new THREE.Uniform(new THREE.Vector3(1, 1, 1))], ['sat', new THREE.Uniform(1.0)], ['lift', new THREE.Uniform(0.0)]]) });
  }
}
const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: isTouch ? 0 : 4 });
composer.addPass(new RenderPass(scene, camera));
const bloom = new BloomEffect({ intensity: 0.55, luminanceThreshold: 0.9, luminanceSmoothing: 0.25, mipmapBlur: true, radius: 0.72, levels: isTouch ? 5 : 7 });
const grade = new GradeEffect();
const tone = new ToneMappingEffect({ mode: ToneMappingMode.AGX });
const vignette = new VignetteEffect({ offset: 0.32, darkness: 0.42 });
const grain = new NoiseEffect({ premultiply: true, blendFunction: BlendFunction.SCREEN }); grain.blendMode.opacity.value = 0.035;
composer.addPass(new EffectPass(camera, bloom, grade, tone));
composer.addPass(isTouch ? new EffectPass(camera, vignette, grain, new SMAAEffect()) : new EffectPass(camera, vignette, grain));

// ------------------------------------------------------------------ loading
const manager = new THREE.LoadingManager();
const loader = new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder);
const texLoader = new THREE.TextureLoader(manager);
let essentialsDone = false;
manager.onProgress = (url, loaded, total) => { if (!essentialsDone) $('bar').style.width = `${Math.round((loaded / total) * 100)}%`; };
const meta = await (await fetch('/scene/meta.json')).json();
const layout = await (await fetch('/scene/layout.json')).json();

// ------------------------------------------------------------------ baked-light material patch
const PI = Math.PI;
const boxes = {
  in: { min: B(WL, YB, 0).setZ(-YB), max: new THREE.Vector3(WR, 2.89, -YF), pos: B(-0.05, 2.2, 1.45) },
  out: { min: new THREE.Vector3(-14, RZ, 3.6), max: new THREE.Vector3(14, 10, 26), pos: B(0.2, -9.5, 1.5) },
};
boxes.in.min.set(WL, 0, -YB);
const LFB = THREE.ShaderChunk.lights_fragment_begin.replace(/#if \( NUM_(POINT|SPOT|SUN|DIR|RECT_AREA)_LIGHTS > 0 \) && defined\( RE_Direct(_RectArea)? \)/g, '#if 0').replace('#if ( NUM_HEMI_LIGHTS > 0 )', '#if 0');
const MAPS = THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', '');
const ENVP = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
  'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );',
  'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );\n\t\t\treflectVec = boxProject( reflectVec );');
function patchBaked(mat, { vc = false, zone = 'in' }) {
  const bx = boxes[zone];
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.bMin = { value: bx.min }; sh.uniforms.bMax = { value: bx.max }; sh.uniforms.bPos = { value: bx.pos };
    sh.vertexShader = 'varying vec3 vWPos;\n' + (vc ? 'attribute vec3 irr;\nvarying vec3 vIrr;\n' : '') + sh.vertexShader.replace('#include <project_vertex>',
      `#include <project_vertex>\n vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;\n${vc ? `vIrr = irr * irr * ${(meta.S_VC * PI).toFixed(4)};` : ''}`);
    sh.fragmentShader = `uniform vec3 bMin; uniform vec3 bMax; uniform vec3 bPos; varying vec3 vWPos;\n${vc ? 'varying vec3 vIrr;\n' : ''}
      vec3 boxProject(vec3 v) {
        vec3 n = normalize(v); vec3 a = (bMax - vWPos) / n; vec3 b = (bMin - vWPos) / n;
        vec3 f = max(a, b); float t = min(min(f.x, f.y), f.z);
        return normalize(vWPos + n * t - bPos);
      }\n` + sh.fragmentShader
      .replace('#include <envmap_physical_pars_fragment>', ENVP)
      .replace('#include <lights_fragment_begin>', LFB)
      .replace('#include <lights_fragment_maps>', vc ? MAPS.replace('#if defined( RE_IndirectDiffuse )', '#if defined( RE_IndirectDiffuse )\n\t\tirradiance += vIrr;') : MAPS);
  };
  mat.customProgramCacheKey = () => `baked-${vc}-${zone}`;
}

// ------------------------------------------------------------------ the cafe
const lmTex = {};
for (const z of ['in', 'out']) {
  const t = texLoader.load(`/scene/lm_${z}${isTouch ? '_m' : ''}.webp`);
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.channel = 1; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4;
  lmTex[z] = t;
}
const world = (await loader.loadAsync('/scene/district.glb')).scene;
scene.add(world);
const bakedMats = { in: [], out: [] }, glassMats = { in: [], out: [] };
let doorNode = null;
const matCache = new Map();
world.traverse((o) => {
  if (o.name === 'door') doorNode = o;
  if (!o.isMesh) return;
  let n = o.name, p = o;
  while (p && !/^(LM|VC|EM|GL|FAC|ST)_|^door/.test(p.name)) p = p.parent;
  const grp = p ? p.name : '';
  const zone = /_out/.test(grp) ? 'out' : 'in';
  const kind = grp.startsWith('doorglass') ? 'GL' : grp.startsWith('door') ? 'VC' : grp.split('_')[0];
  const src = o.material;
  const key = `${src.uuid}|${kind}|${zone}`;
  if (matCache.has(key)) { o.material = matCache.get(key); return; }
  let m;
  if (kind === 'LM' || kind === 'VC') {
    m = src.clone(); m.vertexColors = false;
    if (kind === 'LM') { m.lightMap = lmTex[zone]; m.lightMapIntensity = meta.S_LM * PI; }
    if (kind === 'VC' && o.geometry.attributes.color) { o.geometry.setAttribute('irr', o.geometry.attributes.color); o.geometry.deleteAttribute('color'); }
    patchBaked(m, { vc: kind === 'VC', zone });
    if (m.alphaTest > 0 || m.transparent) { m.alphaTest = 0.4; m.transparent = false; m.side = THREE.DoubleSide; }
    if (/leaf|shade|cane|awning|pinkleaf/.test(m.name)) m.side = THREE.DoubleSide;
    bakedMats[zone].push(m);
  } else if (kind === 'EM' || kind === 'FAC') {
    const map = src.emissiveMap || src.map; const s = (src.emissiveIntensity ?? 1);
    m = new THREE.MeshBasicMaterial({ map, color: map ? new THREE.Color(1, 1, 1).multiplyScalar(s * (kind === 'FAC' ? 0.62 : 1.0)) : src.emissive.clone().multiplyScalar(s), side: THREE.DoubleSide, toneMapped: true });
    if (/blueglow|neonglow|streetglow/.test(src.name)) m.color.copy(src.emissive).multiplyScalar(s * 0.6);
    if (/display|menu|shelf/.test(src.name)) m.color.multiplyScalar(0.55);
    if (/shadeglow|shadecane/.test(src.name)) m.color.setRGB(1.0, 0.74, 0.46).multiplyScalar(/_p|cane/.test(src.name) ? 1.25 : 1.0);
    if (/lampdiff/.test(src.name)) m.color.setRGB(4, 2.6, 1.4);
    if (/signbox|vsign/.test(src.name)) m.color.multiplyScalar(1.6);
  } else if (kind === 'GL') {
    if (/mirror/.test(src.name)) { m = new THREE.MeshStandardMaterial({ color: 0xc8ccd0, metalness: 1, roughness: 0.12 }); bakedMats[zone].push(m); patchBaked(m, { zone }); }
    else if (/aboardtxt/.test(src.name)) { m = new THREE.MeshBasicMaterial({ map: src.map, transparent: true, alphaTest: 0.3, color: 0x9a8a80 }); }
    else {
      m = new THREE.MeshStandardMaterial({ color: /fluted/.test(src.name) ? 0xd8dedc : 0xffffff, roughness: /fluted/.test(src.name) ? 0.35 : 0.02, metalness: 0, transparent: true, opacity: /fluted/.test(src.name) ? 0.5 : 0.12, depthWrite: false, side: THREE.DoubleSide });
      patchBaked(m, { zone }); glassMats[zone].push(m);
    }
    o.renderOrder = 2;
  } else { m = new THREE.MeshBasicMaterial({ color: 0x050505 }); }
  for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = maxAniso;
  m.name = src.name; matCache.set(key, m); o.material = m;
  o.matrixAutoUpdate = false; o.updateMatrix();
});
if (doorNode) doorNode.matrixAutoUpdate = true;

// ------------------------------------------------------------------ captured reflections (box projected)
const pmrem = new THREE.PMREMGenerator(renderer);
const envs = {};
function captureEnv(zone) {
  const rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const cc = new THREE.CubeCamera(0.05, 60, rt); cc.position.copy(boxes[zone].pos); scene.add(cc);
  const vis = []; scene.traverse((o) => { if (o.userData.noCapture && o.visible) { vis.push(o); o.visible = false; } });
  cc.update(renderer, scene); vis.forEach((o) => (o.visible = true)); scene.remove(cc);
  const env = pmrem.fromCubemap(rt.texture).texture; rt.dispose(); return env;
}
function applyEnv() {
  for (const z of ['in', 'out']) { envs[z] = captureEnv(z); for (const m of [...bakedMats[z], ...glassMats[z]]) { m.envMap = envs[z]; m.envMapIntensity = /glass|fluted|mirror/.test(m.name) ? 1 : /kitkat|top|splash/.test(m.name) ? 0.22 : 0.55; m.needsUpdate = true; } }
}
applyEnv();

// ------------------------------------------------------------------ people
const charLights = new THREE.Group(); scene.add(charLights);
for (const [x, y, z, c, i] of [[WL + .2, .02, 2.2, 0xffc890, 2.2], [WL + .2, 3.57, 2.2, 0xffc890, 2.2], [WL + .2, 6.75, 2.2, 0xffc890, 2], [WR - .2, 1.62, 2.2, 0xffc890, 2.2], [WR - .2, 6.8, 2.2, 0xffc890, 2], [WR - .2, -2.02, 2.2, 0xffc890, 2],
  [-.76, 5.45, 1.85, 0xffc890, 3.4], [.52, 5.45, 1.85, 0xffc890, 3.4], [.5, 5.0, .9, 0xcfe2ff, 1.4], [-.06, -4.2, 3.4, 0xffe2c0, 7], [2.3, -6.4, 2.4, 0xffe2c0, 4], [5.8, -9.3, 6.0, 0xffb070, 28]]) {
  const l = new THREE.PointLight(c, i, y < -3 ? 14 : 5, 2); l.position.copy(B(x, y, z)); charLights.add(l);
}
const hemi = new THREE.HemisphereLight(0xffe7cc, 0x2a2018, 0.25); scene.add(hemi);

// ------------------------------------------------------------------ people: motion-captured clips + procedural layers
// Like big open-world games: captured clips are played through a mixer and cross-faded between states
// (idle / work / talk / walk), then light procedural layers sit on top (eye contact, lip sync, blinks).
// ground speed of each baked walk cycle (m/s), measured during retargeting
const WALK_SPEED = { player: 0.861, walker_staff: 0.949, walker_guest: 0.728 };
const PEOPLE = [
  { id: 'barista', at: [.30, 5.95, 0], rot: 0, zone: 'in', talker: true, look: true, kind: 'stand' },
  { id: 'barista2', at: [-.78, 5.86, 0], rot: -12, zone: 'in', look: true, kind: 'stand' },
  { id: 'barista3', at: [-.40, 7.05, 0], rot: 180, zone: 'in', kind: 'stand' },
  { id: 'w_red', at: [-.58, -2.12, 0], rot: -90, zone: 'in', kind: 'sit', seat: 0.46 },
  { id: 'w_black', at: [-1.80, -1.90, 0], rot: 90, zone: 'in', kind: 'sit', seat: 0.44 },
  { id: 'm_glasses', at: [.78, 3.05, 0], rot: 90, zone: 'in', kind: 'sit', seat: 0.47 },
  { id: 'm_dark', at: [1.36, 2.16, 0], rot: 180, zone: 'in', kind: 'sit', seat: 0.45 },
  { id: 'out_denim', at: [-1.72, -6.92, PZ], rot: -145, zone: 'out', kind: 'stand' },
  { id: 'out_orange', at: [-1.22, -7.62, PZ], rot: 35, zone: 'out', kind: 'stand' },
  { id: 'out_white', at: [1.30, -4.75, TZ], rot: -95, zone: 'out', kind: 'stand' },
  { id: 'out_kurta', at: [-1.05, -4.55, TZ], rot: 80, zone: 'out', kind: 'stand' },
  { id: 'out_phone', at: [.95, -4.15, TZ], rot: -150, zone: 'out', kind: 'stand' },
  { id: 'walker_staff', at: [.15, 4.45, 0], rot: 180, zone: 'in', kind: 'walk', speed: 0.85,
    path: [[.15, 4.45], [.15, 3.0], [-.14, 1.25], [-.14, -.55], [.12, -1.55], [.12, -2.35]], pauses: { 0: 6, 5: 5 } },
  { id: 'walker_guest', at: [-6.5, -7.78, PZ], rot: 90, zone: 'out', kind: 'walk', speed: 0.8,
    path: [[-6.5, -7.78], [-2.6, -7.86], [2.6, -7.86], [6.8, -7.75]], pauses: { 0: 4, 3: 7 } },
];
const people = [];
const tmpV = new THREE.Vector3(), tmpQ = new THREE.Quaternion(), tmpQ2 = new THREE.Quaternion();
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
function aimBone(bone, dirWorld, amount = 1, axis = null) {
  if (!bone || amount <= 0.001) return;
  bone.updateWorldMatrix(true, false);
  const cur = (axis ? tmpV.copy(axis) : tmpV.set(0, 1, 0)).applyQuaternion(bone.getWorldQuaternion(tmpQ)).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(cur, dirWorld.clone().normalize());
  if (amount < 1) q.slerp(new THREE.Quaternion(), 1 - amount);
  const parentQ = bone.parent.getWorldQuaternion(tmpQ2);
  const worldQ = q.multiply(bone.getWorldQuaternion(new THREE.Quaternion()));
  bone.quaternion.copy(parentQ.invert().multiply(worldQ));
}
const blobTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const r = g.createRadialGradient(64, 64, 4, 64, 64, 62); r.addColorStop(0, 'rgba(0,0,0,0.78)'); r.addColorStop(0.45, 'rgba(0,0,0,0.42)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c);
})();
function blob(w, d, op) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, opacity: op, polygonOffset: true, polygonOffsetFactor: -2 }));
  m.rotation.x = -Math.PI / 2; m.renderOrder = 1; m.userData.noCapture = true; return m;
}
function prepMaterials(root, zone, list) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.frustumCulled = false; o.userData.noCapture = true;
    const m = o.material; m.envMapIntensity = 0.8;
    if (m.map) m.map.anisotropy = maxAniso;
    if (m.alphaTest > 0 || m.transparent) { m.alphaTest = 0.18; m.transparent = false; m.side = THREE.DoubleSide; if (!isTouch) m.alphaToCoverage = true; }
    if (/body/.test(o.name)) m.roughness = 0.52;
    m.envMap = envs[zone] || null; m.needsUpdate = true; list.push(m);
  });
  root.userData.noCapture = true;
}
function setupPerson(P, gltf) {
  const root = gltf.scene; root.position.copy(B(...P.at)); root.rotation.y = THREE.MathUtils.degToRad(P.rot);
  const bones = {}; let face = null; P.zoneMats = [];
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; if (o.isMesh && o.morphTargetDictionary && 'mouthOpen' in o.morphTargetDictionary) face = o; });
  prepMaterials(root, P.zone, P.zoneMats);
  const mixer = new THREE.AnimationMixer(root), acts = {};
  for (const clip of gltf.animations) {
    // root motion of walk cycles is removed in the bake; keep pelvis height/sway only
    acts[clip.name.replace(/\.\d+$/, '')] = mixer.clipAction(clip);
  }
  let first = acts.idle || Object.values(acts)[0];
  const layers = {};
  if (acts.sit) {
    // GTA-style layering: legs/hips from a seated capture, torso/arms/head from a refined upper-body performance
    const mask = (a, lower, n) => mixer.clipAction(new THREE.AnimationClip(n, a.getClip().duration, a.getClip().tracks.filter((t) => LOWER.test(t.name) === lower)));
    layers.base = mask(acts.sit, true, P.id + '_sitL'); layers.base.play(); layers.base.time = Math.random() * layers.base.getClip().duration;
    layers.ups = Object.keys(acts).filter((k) => /^up/.test(k)).map((k) => { const a = mask(acts[k], false, P.id + '_' + k + 'U'); a.name_ = k; return a; });
    layers.cur = layers.ups[(Math.random() * layers.ups.length) | 0]; layers.cur.play(); layers.cur.time = Math.random() * layers.cur.getClip().duration;
    first = layers.cur;
  } else if (first) { first.play(); first.time = Math.random() * first.getClip().duration; }
  mixer.update(0);
  // put the feet on the floor (or the hips on the seat) once, from the captured pose
  root.updateMatrixWorld(true);
  if (P.kind === 'sit' && bones.thigh_l) {
    const hip = bones.thigh_l.getWorldPosition(V()).y; root.position.y += (root.position.y + P.seat + 0.07) - hip;
  } else if (bones.foot_l) {
    const f = Math.min(bones.ball_l?.getWorldPosition(V()).y ?? 9, bones.ball_r?.getWorldPosition(V()).y ?? 9); root.position.y += (root.position.y + 0.035) - f;
  }
  const sh = P.kind === 'sit' ? blob(0.85, 0.85, 0.55) : blob(0.62, 0.62, 0.6); sh.position.set(0, (B(...P.at).y - root.position.y) + 0.006, P.kind === 'sit' ? 0.05 : 0); root.add(sh);
  const fwdW = V(0, 0, 1).applyQuaternion(root.quaternion); const faceAxis = {};
  for (const n of ['head', 'neck_01']) if (bones[n]) faceAxis[n] = fwdW.clone().applyQuaternion(bones[n].getWorldQuaternion(new THREE.Quaternion()).invert()).normalize();
  Object.assign(P, { layers, faceAxis, root, bones, face, mixer, acts, cur: first, upSwap: 9 + Math.random() * 8, blinkT: 2 + Math.random() * 3, mouth: 0, vis: { open: 0, wide: 0, pucker: 0, press: 0 }, seg: 0, dir: 1, wait: 1 + Math.random() * 2,
    moving: 0, pos: { x: P.at[0], y: P.at[1] }, yaw: root.rotation.y, groundY: root.position.y, swapT: 8 + Math.random() * 10 });
  scene.add(root); people.push(P);
  P.cup = makeCup(); P.cup.visible = false; scene.add(P.cup);
  if (P.kind !== 'walk') layout.col.push(['cyl', P.at[0], P.at[1], P.id.startsWith('barista') ? 0.01 : 0.28]);
}
// porcelain cup that follows the hand that holds it
const LOWER = /^(pelvis|thigh_|calf_|foot_|ball_|spine_01)[.]/;
const CUP_MAT = new THREE.MeshStandardMaterial({ color: 0xf3efe8, roughness: 0.18, metalness: 0 });
const COFFEE_MAT = new THREE.MeshStandardMaterial({ color: 0x2a160b, roughness: 0.25 });
function makeCup() {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.LatheGeometry([V(0.0, 0), V(0.024, 0.0), V(0.03, 0.006), V(0.037, 0.05), V(0.039, 0.075), V(0.036, 0.075), V(0.034, 0.05), V(0.026, 0.008), V(0, 0.008)], 20), CUP_MAT);
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.016, 0.004, 6, 14, Math.PI * 1.3), CUP_MAT); handle.position.set(0.041, 0.042, 0); handle.rotation.z = -Math.PI * 0.65;
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.034, 18), COFFEE_MAT); coffee.rotation.x = -Math.PI / 2; coffee.position.y = 0.062;
  g.add(body, handle, coffee); g.traverse((o) => { o.userData.noCapture = true; }); g.userData.noCapture = true;
  return g;
}
// which clips have a cup in hand, and which hand (measured while retargeting)
const CUP_CLIPS = { w_red: { up1: 'r' }, w_black: { up1: 'l', up2: 'r' }, m_glasses: { up2: 'r' }, m_dark: { up2: 'r' }, out_white: { idle: 'r' }, out_kurta: { idle: 'l' } };
function updateCup(P, dt) {
  const key = P.layers.cur ? P.layers.cur.name_ : (P.cur ? P.cur.getClip().name.replace(/[.]\d+$/, '') : '');
  const h0 = (CUP_CLIPS[P.id] || {})[key]; if (h0) P.cupHand = h0;
  const hand = P.cupHand;
  const want = h0 ? 1 : 0; P.cupW = THREE.MathUtils.damp(P.cupW || 0, want, 3, dt);
  P.cup.visible = P.cupW > 0.5 && !!hand && !!P.bones[`hand_${hand}`];
  if (!P.cup.visible) return;
  const hb = P.bones[`hand_${hand}`], hp = hb.getWorldPosition(V()), dir = V(0, 1, 0).applyQuaternion(hb.getWorldQuaternion(new THREE.Quaternion()));
  const head = P.bones.head?.getWorldPosition(V());
  const p = hp.addScaledVector(dir, 0.075); p.y -= 0.035; P.cup.position.copy(p);
  // cups stay level, tilting toward the lips only while sipping
  const near = head ? THREE.MathUtils.clamp(1 - (p.distanceTo(head) - 0.12) / 0.12, 0, 1) : 0;
  const toFace = head ? head.clone().sub(p).setY(0).normalize() : V(0, 0, 1);
  const axis = V(0, 1, 0).cross(toFace).normalize();
  P.cup.quaternion.setFromAxisAngle(axis.lengthSq() > 0 ? axis : V(1, 0, 0), near * 0.55);
}
function fadeTo(P, name, dur = 0.5) {
  const a = P.acts[name]; if (!a || P.cur === a) return;
  a.reset(); a.setEffectiveWeight(1); a.play(); if (P.cur) P.cur.crossFadeTo(a, dur, true); P.cur = a;
}
function walkerUpdate(P, dt) {
  const path = P.path, tgt = path[P.seg];
  let want = 0;
  if (P.wait > 0) P.wait -= dt;
  else {
    const dx = tgt[0] - P.pos.x, dy = tgt[1] - P.pos.y, d = Math.hypot(dx, dy);
    const px = player.pos.x - P.pos.x, py = -player.pos.z - P.pos.y, pd = Math.hypot(px, py);
    const blocked = pd < 1.1 && (px * dx + py * dy) / (pd * Math.max(d, 1e-3)) > 0.2;   // give way to the player
    if (d < 0.08) {
      if (P.seg + P.dir < 0 || P.seg + P.dir >= path.length) { P.dir *= -1; P.wait = (P.pauses[P.seg] ?? 3) * (0.7 + Math.random() * 0.6); }
      P.seg += P.dir;
    } else {
      want = blocked ? 0 : 1;
      const step = Math.min(d, P.speed * P.moving * dt); P.pos.x += dx / d * step; P.pos.y += dy / d * step;
      const yawT = Math.atan2(dx, -dy); let dyaw = yawT - P.yaw; dyaw = Math.atan2(Math.sin(dyaw), Math.cos(dyaw)); P.yaw += dyaw * (1 - Math.exp(-dt * 5));
    }
  }
  P.moving = THREE.MathUtils.damp(P.moving, want, 4, dt);
  // locomotion state machine: walk <-> idle with cross-fades, stride rate matched to ground speed (no foot sliding)
  if (P.moving > 0.5) fadeTo(P, 'walk', 0.35); else if (P.moving < 0.2) fadeTo(P, 'idle', 0.45);
  const w = P.acts.walk; if (w) w.timeScale = THREE.MathUtils.clamp(P.speed * Math.max(P.moving, 0.4) / (WALK_SPEED[P.id] || 0.9), 0.5, 1.5);
  P.root.position.set(P.pos.x, P.groundY, -P.pos.y); P.root.rotation.y = P.yaw;
}
// lip sync: visemes from the word timings of the recorded line
const VIS = [];
for (const [word, t0, t1] of BARISTA_WORDS) {
  const letters = word.toLowerCase().replace(/[^a-z']/g, ''); const n = Math.max(1, letters.length);
  [...letters].forEach((ch, i) => {
    const t = t0 + (t1 - t0) * (i / n);
    const v = /[aeh]/.test(ch) ? { open: .75, wide: .25 } : /[iy]/.test(ch) ? { open: .35, wide: .7 } : /[ouw]/.test(ch) ? { open: .4, pucker: .8 } : /[mbp]/.test(ch) ? { press: .9 } : /[fv]/.test(ch) ? { press: .45, open: .1 } : /[lnrdtsz]/.test(ch) ? { open: .3, wide: .2 } : { open: .25 };
    VIS.push([t, v]);
  });
}
function visemeAt(t) {
  let a = null; for (const x of VIS) { if (x[0] <= t) a = x; else break; }
  return a ? a[1] : {};
}
function animatePeople(t, dt) {
  for (const P of people) {
    if (P.kind === 'walk') walkerUpdate(P, dt);
    // occasionally swap between two idle variations
    if (P.acts.idle2 && P.kind !== 'walk') { P.swapT -= dt; if (P.swapT < 0) { fadeTo(P, P.cur === P.acts.idle ? 'idle2' : 'idle', 1.2); P.swapT = 8 + Math.random() * 12; } }
    if (P.talker) fadeTo(P, P.talking ? 'talk' : 'idle', P.talking ? 0.6 : 1.0);
    if (P.layers.ups && P.layers.ups.length > 1) {
      P.upSwap -= dt;
      if (P.upSwap < 0) { const others = P.layers.ups.filter((a) => a !== P.layers.cur); const nx = others[(Math.random() * others.length) | 0]; nx.reset(); nx.play(); P.layers.cur.crossFadeTo(nx, 1.6, true); P.layers.cur = nx; P.upSwap = 10 + Math.random() * 10; }
    }
    P.mixer.update(dt * (P.kind === 'walk' ? 1 : 0.88));
    updateCup(P, dt);
    const b = P.bones;
    // eye contact layer (on top of the captured motion)
    if (P.look && b.head) {
      const head = b.head.getWorldPosition(V()); const to = camera.position.clone().sub(head); const d = to.length();
      const want = (d < 4.2 && player.inside) ? (P.talking ? 1 : 0.85) : 0;
      P.lookW = THREE.MathUtils.damp(P.lookW || 0, want, want ? 2.5 : 1.5, dt);
      if (P.lookW > 0.01) {
        // turn the face (not the bone's long axis) toward the viewer, split between neck and head
        const fwd = to.normalize();
        if (b.neck_01) aimBone(b.neck_01, fwd, P.lookW * 0.35, P.faceAxis.neck_01);
        aimBone(b.head, fwd, P.lookW * 0.75, P.faceAxis.head);
      }
    }
    if (P.face) {
      const d = P.face.morphTargetDictionary, inf = P.face.morphTargetInfluences;
      P.blinkT -= dt; let blink = 0;
      if (P.blinkT < 0.14) blink = Math.sin(Math.max(0, P.blinkT) / 0.14 * Math.PI);
      if (P.blinkT < 0) P.blinkT = 2.2 + Math.random() * 3.8;
      const target = P.talking ? visemeAt(P.lineT || 0) : {};
      const amp = P.talking ? THREE.MathUtils.clamp(P.mouth * 2.2, 0.25, 1) : 0;
      for (const k of ['open', 'wide', 'pucker', 'press']) P.vis[k] = THREE.MathUtils.damp(P.vis[k], (target[k] || 0) * amp, 22, dt);
      const set = (n, v) => { if (n in d) inf[d[n]] = v; };
      set('blink', blink); set('mouthOpen', P.vis.open * 0.9); set('wide', P.vis.wide * 0.6); set('pucker', P.vis.pucker * 0.7); set('press', P.vis.press * 0.6);
      set('smile', THREE.MathUtils.damp(inf[d.smile] || 0, P.smile ?? 0.12, 3, dt)); set('browUp', P.talking ? 0.15 + 0.25 * Math.max(0, Math.sin(t * 2.3)) : 0.05);
    }
  }
}
const peopleLoads = PEOPLE.map((P) => loader.loadAsync(`/people/${P.id}.glb`).then((g) => setupPerson(P, g)).catch((e) => console.warn('person', P.id, e)));

// ------------------------------------------------------------------ first person: arms + camera bob from the same walk capture
let arms = null;
const ARM_BONES = /lowerarm|hand|thumb|index|middle|ring|pinky/;
loader.loadAsync('/people/player.glb').then((g) => {
  const root = g.scene; const bones = {};
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; });
  root.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    if (!/body|t-shirt|casualsuit|shirt/.test(o.name)) { o.visible = false; return; }
    const geo = o.geometry, idx = geo.index, si = geo.attributes.skinIndex, sw = geo.attributes.skinWeight, sk = o.skeleton;
    const armV = new Uint8Array(si.count);
    for (let v = 0; v < si.count; v++) {
      let best = 0, bw = -1; for (let k = 0; k < 4; k++) { const w = sw.getComponent(v, k); if (w > bw) { bw = w; best = si.getComponent(v, k); } }
      armV[v] = ARM_BONES.test(sk.bones[best].name) ? 1 : 0;
    }
    const keep = []; for (let i = 0; i < idx.count; i += 3) { const a = idx.getX(i), b = idx.getX(i + 1), c = idx.getX(i + 2); if (armV[a] && armV[b] && armV[c]) keep.push(a, b, c); }
    geo.setIndex(keep); o.frustumCulled = false; o.renderOrder = 5;
  });
  const mats = []; prepMaterials(root, 'out', mats);
  const mixer = new THREE.AnimationMixer(root), acts = {};
  for (const c of g.animations) acts[c.name.replace(/\.\d+$/, '')] = mixer.clipAction(c);
  acts.idle?.play(); acts.walk?.play(); if (acts.walk) acts.walk.setEffectiveWeight(0);
  if (acts.reach) { acts.reach.setLoop(THREE.LoopOnce); acts.reach.clampWhenFinished = true; }
  // camera bob curve sampled from the captured walker's pelvis height
  const wc = g.animations.find((c) => /^walk/.test(c.name)), tr = wc?.tracks.find((x) => /pelvis\.position/.test(x.name));
  let bob = null;
  if (tr) { const ys = []; for (let i = 1; i < tr.values.length; i += 3) ys.push(tr.values[i]); const m = ys.reduce((a, b) => a + b, 0) / ys.length; bob = { times: tr.times, ys: ys.map((y) => y - m), dur: wc.duration }; }
  mixer.update(0); root.updateMatrixWorld(true);
  const sh = bones.upperarm_l.getWorldPosition(V()).add(bones.upperarm_r.getWorldPosition(V())).multiplyScalar(0.5);
  const holder = new THREE.Group(); holder.add(root); root.position.set(-sh.x, -sh.y, -sh.z);
  camera.add(holder); holder.position.set(0, -0.15, -0.02); holder.rotation.y = Math.PI;
  arms = { root, holder, bones, mixer, acts, bob, mats };
});
function bobAt(tm) {
  const b = arms?.bob; if (!b) return 0; const t = tm % b.dur; let i = 0; while (i < b.times.length - 1 && b.times[i + 1] < t) i++; return b.ys[i] || 0;
}
const camRight = V(), qa = new THREE.Quaternion();
function animateArms(t, dt) {
  if (!arms) return;
  const { acts, mixer, bones: b } = arms, sp = player.speedNorm;
  const ww = THREE.MathUtils.clamp(sp * 1.4, 0, 1);
  acts.walk?.setEffectiveWeight(ww); acts.idle?.setEffectiveWeight(1 - ww);
  if (acts.walk) acts.walk.timeScale = THREE.MathUtils.clamp(player.vel.length() / WALK_SPEED.player, 0.4, 2.2);
  mixer.update(dt);
  // first-person correction (the equivalent of a game's FP animation set): bring the forearms into the lower edge of view
  camera.updateMatrixWorld(); camRight.set(1, 0, 0).transformDirection(camera.matrixWorld);
  for (const s of ['l', 'r']) {
    b[`upperarm_${s}`]?.rotateOnWorldAxis(camRight, 0.28 + 0.22 * ww); b[`lowerarm_${s}`]?.rotateOnWorldAxis(camRight, 0.7 + 0.25 * ww);
    for (const f of ['index', 'middle', 'ring', 'pinky']) for (const k of ['01', '02', '03']) { const bn = b[`${f}_${k}_${s}`]; if (bn) bn.rotateX(0.38); }
  }
  // interaction IK: the right hand reaches for the door handle while the door swings open
  if (player.reach > 0.01) {
    const handle = B(0.56, YF - 0.12, 1.05); const w = THREE.MathUtils.smoothstep(player.reach, 0, 1);
    const sh = b.upperarm_r.getWorldPosition(V()); const dir = handle.clone().sub(sh); const dist = dir.length(); dir.normalize();
    const camDown = V(0, -1, 0); const bend = THREE.MathUtils.clamp(1 - dist / 0.62, 0, 0.6);
    aimBone(b.upperarm_r, dir.clone().lerp(camDown, 0.25 + bend).normalize(), w);
    aimBone(b.lowerarm_r, handle.clone().sub(b.lowerarm_r.getWorldPosition(V())).normalize(), w);
    aimBone(b.hand_r, handle.clone().sub(b.hand_r.getWorldPosition(V())).normalize().lerp(V(0, 1, 0), 0.3), w * 0.8);
  }
  arms.holder.visible = state !== 'end';
  player.camBob = bobAt(acts.walk ? acts.walk.time : 0) * ww;
}

// ------------------------------------------------------------------ player, collisions, ground
const player = { pos: B(0.10, -13.2), yaw: 0, pitch: -0.02, vel: new THREE.Vector3(), eye: 1.62, stepPhase: 0, speedNorm: 0, inside: false, reach: 0, y: RZ, locked: false };
function groundAt(bx, by) {
  if (by >= YF) return 0;
  const onTerraceX = bx > -2.42 && bx < 2.15;
  if (by >= YF - 0.5 && onTerraceX) return 0;
  if (by >= YF - 0.82 && onTerraceX) return -0.2;
  if (by >= TY && onTerraceX) return TZ;
  if (by >= TY - 0.33 && onTerraceX) return -0.56;
  if (by >= -8.0) return PZ;
  return RZ;
}
const R = 0.22;
function collide(p) {
  // p: {x,y} in blender coords
  for (const c of layout.col) {
    if (c[0] === 'box') {
      const [, x0, x1, y0, y1] = c;
      const cx = Math.max(x0, Math.min(p.x, x1)), cy = Math.max(y0, Math.min(p.y, y1));
      let dx = p.x - cx, dy = p.y - cy; const d = Math.hypot(dx, dy);
      if (d < R) {
        if (d < 1e-5) { // inside: push out the shortest way
          const o = [[p.x - x0 + R, -1, 0], [x1 - p.x + R, 1, 0], [p.y - y0 + R, 0, -1], [y1 - p.y + R, 0, 1]].sort((a, b) => a[0] - b[0])[0];
          p.x += o[1] * o[0]; p.y += o[2] * o[0];
        } else { p.x = cx + dx / d * R; p.y = cy + dy / d * R; }
      }
    } else {
      const [, x, y, r] = c; const dx = p.x - x, dy = p.y - y, d = Math.hypot(dx, dy), m = r + R;
      if (d < m && d > 1e-5) { p.x = x + dx / d * m; p.y = y + dy / d * m; }
    }
  }
  for (const P of people) if (P.kind === 'walk') { const dx = p.x - P.pos.x, dy = p.y - P.pos.y, d = Math.hypot(dx, dy), m = 0.27 + R; if (d < m && d > 1e-5) { p.x = P.pos.x + dx / d * m; p.y = P.pos.y + dy / d * m; } }
  // shell
  if (p.y > YF - 0.05) {
    const doorOpen = door.open > 0.6;
    if (p.y < YF + 0.25 && !(p.x > -0.36 && p.x < 0.62 && doorOpen)) { if (p.y > YF - 0.05 && p.y < YF + .22) p.y = (p.y < YF + .08) ? YF - 0.05 - 0.001 : YF + 0.23; }
    p.x = Math.max(WL + R, Math.min(WR - R, p.x)); p.y = Math.min(YB - R, p.y);
  } else {
    p.x = Math.max(-8.5, Math.min(8.5, p.x)); p.y = Math.max(-17.5, p.y);
  }
}
// door: hinge on the left mullion, swings out to the street
const door = { open: 0, target: 0 };
function updateDoor(dt) {
  const bx = player.pos.x, by = -player.pos.z;
  door.target = (Math.abs(bx - 0.12) < 1.3 && by > YF - 2.0 && by < YF + 1.6) ? 1 : 0;
  const prev = door.open; door.open = THREE.MathUtils.damp(door.open, door.target, door.target ? 3.2 : 1.8, dt);
  if (doorNode) doorNode.rotation.y = -door.open * 1.45;
  if (prev < 0.05 && door.open >= 0.05) sfx('door');
}

// ------------------------------------------------------------------ input
const keys = new Set();
addEventListener('keydown', (e) => { keys.add(e.code); if (e.code === 'KeyE') interact(); if (e.code === 'KeyF') $('fps').hidden = !$('fps').hidden; });
addEventListener('keyup', (e) => keys.delete(e.code));
canvas.addEventListener('click', () => { if (state === 'play' && !isTouch && document.pointerLockElement !== canvas) canvas.requestPointerLock(); });
addEventListener('mousemove', (e) => {
  if (document.pointerLockElement !== canvas || state !== 'play') return;
  player.yaw -= e.movementX * 0.0022; player.pitch = THREE.MathUtils.clamp(player.pitch - e.movementY * 0.0022, -1.35, 1.35);
});
const stick = { id: null, x: 0, y: 0, cx: 0, cy: 0 }, look = { id: null, x: 0, y: 0 };
const zone = $('stickzone'), stickEl = $('stick'), nub = $('nub');
addEventListener('touchstart', (e) => {
  if (state !== 'play') return;
  for (const t of e.changedTouches) {
    const z = zone.getBoundingClientRect();
    if (stick.id === null && t.clientX < z.right && t.clientY > z.top) {
      stick.id = t.identifier; stick.cx = t.clientX; stick.cy = t.clientY; stickEl.style.left = `${t.clientX}px`; stickEl.style.top = `${t.clientY - z.top}px`; stickEl.style.opacity = 1;
    } else if (look.id === null && !(t.target.closest && t.target.closest('button'))) { look.id = t.identifier; look.x = t.clientX; look.y = t.clientY; }
  }
}, { passive: true });
addEventListener('touchmove', (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === stick.id) {
      let dx = t.clientX - stick.cx, dy = t.clientY - stick.cy; const d = Math.hypot(dx, dy), m = 52;
      if (d > m) { dx *= m / d; dy *= m / d; }
      stick.x = dx / m; stick.y = dy / m; nub.style.transform = `translate(${dx}px, ${dy}px)`;
    } else if (t.identifier === look.id) {
      player.yaw -= (t.clientX - look.x) * 0.0052; player.pitch = THREE.MathUtils.clamp(player.pitch - (t.clientY - look.y) * 0.0045, -1.3, 1.3);
      look.x = t.clientX; look.y = t.clientY;
    }
  }
}, { passive: true });
const endTouch = (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === stick.id) { stick.id = null; stick.x = stick.y = 0; nub.style.transform = ''; stickEl.style.opacity = .7; }
    if (t.identifier === look.id) look.id = null;
  }
};
addEventListener('touchend', endTouch); addEventListener('touchcancel', endTouch);
$('act').addEventListener('click', () => interact());
$('act').textContent = 'Order a coffee';

// ------------------------------------------------------------------ audio
let actx = null, sounds = {}, ambIn, ambOut, ambInLP, ambOutLP, voiceAnalyser, master;
async function loadBuf(url) { const r = await fetch(url); return actx.decodeAudioData(await r.arrayBuffer()); }
async function startAudio() {
  actx = new (window.AudioContext || window.webkitAudioContext)();
  master = actx.createGain(); master.gain.value = 0.9; master.connect(actx.destination);
  const [bi, bo, bv, bd] = await Promise.all(['/audio/ambience_inside.mp3', '/audio/ambience_outside.mp3', '/audio/barista_line.mp3', '/audio/door.mp3'].map((u) => loadBuf(u).catch(() => null)));
  sounds = { bv, bd };
  const loop = (buf) => { const s = actx.createBufferSource(); s.buffer = buf; s.loop = true; const g = actx.createGain(); g.gain.value = 0; const f = actx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 20000; s.connect(f).connect(g).connect(master); s.start(0, Math.random() * buf.duration); return [g, f]; };
  if (bi) [ambIn, ambInLP] = loop(bi);
  if (bo) [ambOut, ambOutLP] = loop(bo);
}
function updateAudio(dt) {
  if (!actx || !ambIn) return;
  const by = -player.pos.z; const inside = THREE.MathUtils.smoothstep(by, YF - 0.6, YF + 1.2);
  const openness = door.open;
  ambIn.gain.setTargetAtTime(0.95 * inside + 0.32 * (1 - inside) * (0.35 + 0.65 * openness) * THREE.MathUtils.clamp(1 - (YF - by) / 9, 0.1, 1), actx.currentTime, 0.15);
  ambOut.gain.setTargetAtTime(0.85 * (1 - inside) + 0.12 * inside * (0.3 + 0.7 * openness), actx.currentTime, 0.15);
  ambInLP.frequency.setTargetAtTime(inside > 0.5 ? 20000 : 900 + 9000 * openness, actx.currentTime, 0.2);
  ambOutLP.frequency.setTargetAtTime(inside < 0.5 ? 20000 : 700 + 6000 * openness, actx.currentTime, 0.2);
}
function sfx(name) {
  if (!actx || !sounds.bd || name !== 'door') return;
  const s = actx.createBufferSource(); s.buffer = sounds.bd; const g = actx.createGain(); g.gain.value = 0.5; s.connect(g).connect(master); s.start();
}
function playLine(onEnd) {
  const P = people.find((p) => p.talker);
  if (!actx || !sounds.bv) {   // no audio (blocked / failed): still perform the line
    if (P) { P.talking = true; P.silentStart = performance.now(); }
    setTimeout(() => { if (P) { P.talking = false; P.mouth = 0; } onEnd(); }, 8300); return;
  }
  const s = actx.createBufferSource(); s.buffer = sounds.bv;
  const pan = actx.createPanner(); pan.panningModel = 'HRTF'; pan.distanceModel = 'inverse'; pan.refDistance = 1.2;
  const head = P?.bones.head?.getWorldPosition(new THREE.Vector3()) || B(.3, 5.95, 1.65);
  pan.positionX.value = head.x; pan.positionY.value = head.y; pan.positionZ.value = head.z;
  voiceAnalyser = actx.createAnalyser(); voiceAnalyser.fftSize = 512;
  const g = actx.createGain(); g.gain.value = 1.35;
  s.connect(voiceAnalyser); s.connect(pan).connect(g).connect(master);
  if (P) { P.talking = true; P.lineStart = actx.currentTime; }
  s.onended = () => { if (P) { P.talking = false; P.mouth = 0; } voiceAnalyser = null; onEnd(); };
  s.start();
}
const vbuf = new Float32Array(512);
function updateListener() {
  const PT = people.find((q) => q.talker);
  if (PT && PT.talking && PT.silentStart) { PT.lineT = (performance.now() - PT.silentStart) / 1000; PT.mouth = 0.45; }
  if (!actx) return;
  const L = actx.listener, f = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion), p = camera.position;
  if (L.positionX) { L.positionX.value = p.x; L.positionY.value = p.y; L.positionZ.value = p.z; L.forwardX.value = f.x; L.forwardY.value = f.y; L.forwardZ.value = f.z; L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0; }
  else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, 0, 1, 0); }
  const P = people.find((q) => q.talker);
  if (P && P.talking && actx) P.lineT = actx.currentTime - (P.lineStart || 0);
  if (voiceAnalyser && P) {
    voiceAnalyser.getFloatTimeDomainData(vbuf); let e = 0; for (const v of vbuf) e += v * v; e = Math.sqrt(e / vbuf.length);
    P.mouth = THREE.MathUtils.lerp(P.mouth, THREE.MathUtils.clamp((e - 0.008) * 6, 0, 1), 0.5);
  }
}

// ------------------------------------------------------------------ ordering + ending
const ORDER_SPOT = { x: 0.34, y: 4.72 };
let state = 'intro', nearCounter = false;
function interact() {
  if (state !== 'play' || !nearCounter) return;
  state = 'menu'; document.exitPointerLock?.(); keys.clear(); stick.x = stick.y = 0;
  $('menu').hidden = false; $('prompt').hidden = true; $('act').hidden = true;
}
function buildMenu() {
  const list = $('menulist'); list.innerHTML = '';
  for (const [sec, items] of MENU) {
    const h = document.createElement('h3'); h.textContent = sec; list.append(h);
    for (const [name, price] of items) {
      const b = document.createElement('button'); b.className = 'item'; b.innerHTML = `${name}<span>₹${price}</span>`;
      b.onclick = () => order(name); list.append(b);
    }
  }
}
$('menuclose').onclick = () => { $('menu').hidden = true; state = 'play'; };
function subtitle(html, ms) { const s = $('subtitle'); s.innerHTML = html; s.hidden = false; if (ms) setTimeout(() => (s.hidden = true), ms); }
function order(name) {
  $('menu').hidden = true; state = 'talk';
  subtitle(`<b>You:</b> One ${name.toLowerCase()}, please.`, 2400);
  const P = people.find((p) => p.talker); if (P) P.smile = 0.45;
  setTimeout(() => {
    const parts = BARISTA_LINE; let t = 0;
    parts.forEach(([txt, at]) => setTimeout(() => subtitle(`<b>Barista:</b> ${txt}`), at * 1000));
    playLine(() => setTimeout(finish, 900));
  }, 2500);
}
function finish() {
  state = 'end'; $('subtitle').hidden = true; $('hud').hidden = true;
  $('maplink').href = MAPS_URL; $('mapframe').src = MAPS_EMBED; $('end').hidden = false;
}
$('again').onclick = () => { $('end').hidden = true; $('hud').hidden = false; state = 'play'; const P = people.find((p) => p.talker); if (P) P.smile = 0.15; };

// ------------------------------------------------------------------ main loop (locked to 30 fps, adaptive resolution)
const clock = new THREE.Clock(); let acc = 0, last = performance.now(), fpsN = 0, fpsT = 0, slow = 0, fast = 0;
const TARGET = 1000 / 30;
function fixAspect() {
  const a = innerWidth / Math.max(1, innerHeight);
  if (!(camera.aspect > 0) || !isFinite(camera.aspect) || Math.abs(camera.aspect - a) > 1e-3) { camera.aspect = a > 0 ? a : 1; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, Math.max(1, innerHeight)); composer.setSize(innerWidth, Math.max(1, innerHeight)); }
}
function step(dt, t) {
  fixAspect();
  // movement
  let fx = 0, fz = 0;
  if (state === 'play') {
    if (keys.has('KeyW') || keys.has('ArrowUp')) fz += 1; if (keys.has('KeyS') || keys.has('ArrowDown')) fz -= 1;
    if (keys.has('KeyD') || keys.has('ArrowRight')) fx += 1; if (keys.has('KeyA') || keys.has('ArrowLeft')) fx -= 1;
    if (stick.id !== null) { fx += stick.x; fz -= stick.y; }
  }
  const len = Math.hypot(fx, fz); if (len > 1) { fx /= len; fz /= len; }
  const speed = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 1.75 : 1.0);
  const sin = Math.sin(player.yaw), cos = Math.cos(player.yaw);
  const want = new THREE.Vector3((fx * cos - fz * sin) * speed, 0, (-fx * sin - fz * cos) * speed);
  player.vel.lerp(want, 1 - Math.exp(-dt * 6));
  const p = { x: player.pos.x + player.vel.x * dt, y: -(player.pos.z + player.vel.z * dt) };
  collide(p); player.pos.x = p.x; player.pos.z = -p.y;
  const sp = player.vel.length(); player.speedNorm = THREE.MathUtils.clamp(sp / 1.0, 0, 1.6);
  player.stepPhase += dt * (2 * Math.PI) * (0.55 + sp * 0.5) * (sp > 0.05 ? 1 : 0);
  const gy = groundAt(p.x, p.y); player.y = THREE.MathUtils.damp(player.y, gy, 12, dt);
  player.inside = p.y > YF;
  const bob = (player.camBob || 0) * 0.55, sway = Math.sin(player.stepPhase) * 0.005 * Math.min(player.speedNorm, 1.2);
  camera.position.set(player.pos.x + cos * sway, player.y + player.eye + bob, player.pos.z - sin * sway);
  // auto-face the barista while he talks
  if (state === 'talk') {
    const P = people.find((q) => q.talker); if (P?.bones.head) {
      const h = P.bones.head.getWorldPosition(new THREE.Vector3()).sub(camera.position);
      const ty = Math.atan2(-h.x, -h.z), tp = Math.atan2(h.y, Math.hypot(h.x, h.z));
      let dy = ty - player.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); player.yaw += dy * (1 - Math.exp(-dt * 2.5)); player.pitch += (tp - player.pitch) * (1 - Math.exp(-dt * 2.5));
    }
  }
  camera.rotation.set(player.pitch, player.yaw, Math.sin(player.stepPhase) * 0.004 * player.speedNorm, 'YXZ');
  // counter prompt
  const dOrder = Math.hypot(p.x - ORDER_SPOT.x, p.y - ORDER_SPOT.y); const facing = Math.cos(player.yaw) > 0.45;   // looking toward the counter (-z)
  nearCounter = state === 'play' && dOrder < 0.95 && facing;
  $('prompt').hidden = !nearCounter || isTouch; $('act').hidden = !(nearCounter && isTouch);
  player.reach = THREE.MathUtils.damp(player.reach, (door.open > 0.02 && door.open < 0.9 && door.target && Math.abs(-player.pos.z - YF) < 1.1) ? 1 : 0, 6, dt);
  // zone dependent grading: warm cafe vs sodium street
  const inside = THREE.MathUtils.smoothstep(p.y, YF - 0.5, YF + 1.5);
  grade.uniforms.get('wb').value.set(THREE.MathUtils.lerp(1.0, 0.97, inside), THREE.MathUtils.lerp(0.98, 0.97, inside), THREE.MathUtils.lerp(1.0, 1.0, inside));
  grade.uniforms.get('exposure').value = THREE.MathUtils.lerp(0.78, 0.95, inside);
  grade.uniforms.get('sat').value = THREE.MathUtils.lerp(1.0, 1.06, inside);
  updateDoor(dt); animatePeople(t, dt); animateArms(t, dt); updateAudio(dt); updateListener();
}
renderer.setAnimationLoop(() => {
  const now = performance.now(); const el = now - last;
  if (el < TARGET - 1.5) return;
  last = now - (el % TARGET > 4 ? 0 : el % TARGET);
  const dt = Math.min(el / 1000, 0.1); const t = clock.getElapsedTime();
  if (state !== 'intro') step(dt, t);
  const t0 = performance.now(); composer.render(dt); const ft = performance.now() - t0;
  // adaptive resolution keeps us at 30
  if (el > TARGET * 1.18) { slow++; fast = 0; } else if (el < TARGET * 1.05) { fast++; slow = 0; }
  if (slow > 12 && dpr > 0.55) { dpr = Math.max(0.55, dpr - 0.1); renderer.setPixelRatio(dpr); composer.setSize(innerWidth, innerHeight); slow = 0; }
  if (fast > 150 && dpr < DPR_MAX) { dpr = Math.min(dpr + 0.1, DPR_MAX); renderer.setPixelRatio(dpr); composer.setSize(innerWidth, innerHeight); fast = 0; }
  fpsN++; fpsT += el; if (fpsT > 1000) { $('fps').textContent = `${Math.round(fpsN * 1000 / fpsT)} fps · ${dpr.toFixed(2)}x · ${renderer.info.render.calls} calls · ${(renderer.info.render.triangles / 1000).toFixed(0)}k tris`; fpsN = 0; fpsT = 0; }
});
const fitFov = () => { camera.fov = innerWidth < innerHeight ? 82 : (isTouch ? 72 : 70); };
fitFov();
addEventListener('resize', () => { fitFov(); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight); });

// ------------------------------------------------------------------ start
buildMenu();
essentialsDone = true; $('bar').style.width = '100%'; $('loadtxt').textContent = 'Ready';
const enterBtn = $('enter'); enterBtn.disabled = false;
camera.position.copy(player.pos).setY(RZ + player.eye); camera.rotation.set(player.pitch, player.yaw, 0, 'YXZ');
enterBtn.onclick = async () => {
  $('intro').hidden = true; $('hud').hidden = false; state = 'play';
  if (!isTouch) canvas.requestPointerLock();
  else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
  await startAudio();
};
Promise.all(peopleLoads).then(() => { applyEnvPeople(); });
function applyEnvPeople() { for (const P of people) for (const m of P.zoneMats) { m.envMap = envs[P.zone]; m.needsUpdate = true; } }
window.__dbg = { get arms() { return arms; }, walk(v = 1) { player.vel.set(0, 0, -1.35 * v); }, frame(n = 1, dt = 1 / 30) { for (let i = 0; i < n; i++) { step(dt, clock.getElapsedTime()); composer.render(dt); } return renderer.info.render.calls + ' calls ' + renderer.info.render.triangles + ' tris'; }, grade, player, camera, people, renderer, scene, setView(bx, by, yaw = 0, pitch = 0) { player.pos.copy(B(bx, by)); player.yaw = yaw; player.pitch = pitch; player.y = groundAt(bx, by); if (state === 'intro') { state = 'play'; $('intro').hidden = true; $('hud').hidden = false; } } };
