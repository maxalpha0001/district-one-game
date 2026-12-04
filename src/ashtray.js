// A round black ceramic ashtray for the high table on the terrace (the socials table):
// a turned bowl with three cigarette rests cut into the rim, a bed of ash and one stubbed-out cigarette.
// Built from code (no download), about 11 cm across and 3 cm tall. Origin = centre of its base.
import * as THREE from 'three';

const NOTCHES = 3, NOTCH_W = 0.2, NOTCH_D = 0.011;     // three rests, ~0.2 rad wide, 11 mm deep

function bowl() {
  // profile (radius, height): base, outer wall, rounded rim, inner wall, floor
  const pts = [[0, 0], [0.050, 0], [0.054, 0.002], [0.056, 0.006], [0.056, 0.024], [0.055, 0.029], [0.052, 0.031], [0.048, 0.031],
    [0.045, 0.029], [0.043, 0.022], [0.040, 0.014], [0.034, 0.010], [0.0, 0.009]].map(([r, y]) => new THREE.Vector2(r, y));
  const g = new THREE.LatheGeometry(pts, 120);
  // cut the rests: pull the rim down in a soft U at three evenly spaced angles
  const p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i); if (v.y < 0.016) continue;
    const a = Math.atan2(v.z, v.x), r = Math.hypot(v.x, v.z); if (r < 0.04) continue;
    let d = Infinity; for (let k = 0; k < NOTCHES; k++) { let da = a - (k * 2 * Math.PI / NOTCHES + 0.4); da = Math.atan2(Math.sin(da), Math.cos(da)); d = Math.min(d, Math.abs(da)); }
    if (d > NOTCH_W) continue;
    const u = Math.cos((d / NOTCH_W) * Math.PI / 2);                  // 1 at the centre of the rest, 0 at its edge
    const depth = NOTCH_D * u * Math.min(1, (v.y - 0.016) / 0.015);     // only the top of the wall dips
    p.setY(i, v.y - depth);
  }
  g.computeVertexNormals();
  return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x141210, roughness: 0.32, metalness: 0.0 }));
}

function ash() {
  // a low, lumpy mound of grey ash on the floor of the bowl
  const g = new THREE.CircleGeometry(0.036, 40, 0, Math.PI * 2); g.rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), r = Math.hypot(x, z) / 0.036;
    p.setY(i, 0.0105 + 0.004 * (1 - r * r) * (0.6 + 0.4 * Math.sin(x * 310 + z * 170) * Math.cos(z * 260)));
  }
  g.computeVertexNormals();
  return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x6f6a63, roughness: 1 }));
}

function butt() {
  // a stubbed cigarette lying in the first rest, its burnt end down in the ash
  const grp = new THREE.Group();
  const paper = new THREE.Mesh(new THREE.CylinderGeometry(0.0039, 0.0039, 0.026, 16), new THREE.MeshStandardMaterial({ color: 0xe9e3d6, roughness: 0.85 }));
  const filter = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.017, 16), new THREE.MeshStandardMaterial({ color: 0xc98a45, roughness: 0.7 }));
  const burnt = new THREE.Mesh(new THREE.CylinderGeometry(0.0034, 0.0039, 0.004, 16), new THREE.MeshStandardMaterial({ color: 0x2a2622, roughness: 1 }));
  paper.position.y = 0; filter.position.y = 0.0215; burnt.position.y = -0.015;
  const bend = new THREE.Group(); bend.add(paper, filter, burnt); bend.rotation.z = -0.08;  // slightly crushed
  grp.add(bend);
  // lie along the rest: filter end out over the rim, burnt end down into the bowl
  const a = 0.4; grp.position.set(Math.cos(a) * 0.044, 0.021, Math.sin(a) * 0.044);
  grp.rotation.set(0, -a, 0); grp.rotateZ(-Math.PI / 2 + 0.5);    // +Y (the filter) points out and up over the rim
  return grp;
}

export function makeAshtray() {
  const g = new THREE.Group(); g.name = 'ashtray';
  g.add(bowl(), ash(), butt());
  g.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return g;
}
