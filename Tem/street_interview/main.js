import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';

const W = 1080, H = 1920, DUR = 22.4;
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const wrapPi = a => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/* ---------- asset loading (everything is embedded in this one file) ---------- */
async function assetBytes(id) {
  const el = $('a_' + id);
  const s = el.textContent.trim();
  const bin = atob(s);
  const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  const stream = new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'));
  return await new Response(stream).arrayBuffer();
}
const loader = new GLTFLoader();
const gltfCache = {};
async function loadGLB(id) {
  if (!gltfCache[id]) {
    const buf = await assetBytes(id);
    const g = await new Promise((res, rej) => loader.parse(buf, '', res, rej));
    const kill = [];
    g.scene.traverse(o => {
      const mats = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
      if (o.isLight || /^(COL_|UCX_|collider|interact_)/i.test(o.name) || mats.some(m => /collider/i.test(m.name || ''))) kill.push(o);
    });
    kill.forEach(o => o.parent && o.parent.remove(o));
    gltfCache[id] = g;
  }
  return gltfCache[id];
}

/* ---------- renderer / scene ---------- */
const cv = $('cv');
const renderer = new THREE.WebGLRenderer({canvas: cv, antialias: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const HORIZON = new THREE.Color('#dcebf5');
scene.fog = new THREE.Fog(HORIZON, 38, 210);

// sky dome
{
  const g = new THREE.SphereGeometry(400, 32, 16);
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {top: {value: new THREE.Color('#4f93d8')}, mid: {value: new THREE.Color('#9cc8ee')}, hor: {value: HORIZON}},
    vertexShader: 'varying vec3 vP; void main(){ vP=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec3 vP; uniform vec3 top,mid,hor; void main(){ float h=clamp(vP.y,0.,1.); vec3 c=mix(hor,mid,smoothstep(0.,.25,h)); c=mix(c,top,smoothstep(.2,.9,h)); gl_FragColor=vec4(c,1.); }'
  });
  const sky = new THREE.Mesh(g, m); sky.renderOrder = -10; scene.add(sky);
}
scene.add(new THREE.HemisphereLight(0xdcecff, 0xa59a88, 1.05));
const sun = new THREE.DirectionalLight(0xfff1da, 2.6);
sun.position.set(6, 22, 16); sun.target.position.set(0, 0, 6);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, {left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 70});
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 3;
scene.add(sun, sun.target);
const fill = new THREE.DirectionalLight(0xcfe0ff, 0.55); fill.position.set(-10, 8, -4); scene.add(fill);

// ground beyond the sidewalks
{
  const m = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshStandardMaterial({color: 0xb7b09f, roughness: 1}));
  m.rotation.x = -Math.PI / 2; m.position.y = -0.02; m.receiveShadow = true; scene.add(m);
}

/* ---------- helpers ---------- */
function shadowify(o, cast = true, recv = true) {
  o.traverse(n => { if (n.isMesh) { n.castShadow = cast; n.receiveShadow = recv; } });
}
// wrapper: centre x, front (max z) at z=0, base at y=0
function normalized(model) {
  model.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(model);
  const g = new THREE.Group();
  model.position.set(-(b.min.x + b.max.x) / 2, -b.min.y, -b.max.z);
  g.add(model);
  g.userData = {w: b.max.x - b.min.x, d: b.max.z - b.min.z, h: b.max.y - b.min.y};
  return g;
}
const inst = (gl) => SkeletonUtils.clone(gl.scene);

/* ---------- the street ---------- */
const SIDEWALK_Y = 0.18, SW_Z = 6.45;     // near sidewalk centre line
const movers = [];                         // things animated as a function of t
async function buildStreet() {
  const road = await loadGLB('road');
  for (let i = -7; i <= 7; i++) {
    const r = inst(road); r.rotation.y = -Math.PI / 2; r.position.set(i * 20, 0, 0);
    shadowify(r, false, true); scene.add(r);
  }
  // buildings, both sides
  const names = ['terrace', 'shop', 'apt', 'house', 'cottage', 'shop', 'terrace', 'apt', 'house'];
  const gls = {}; for (const n of new Set([...names, 'petrol'])) gls[n] = await loadGLB(n);
  for (const side of [-1, 1]) {
    const R = rng(side > 0 ? 7 : 19);
    let x = -150 - R() * 6;
    let k = side > 0 ? 3 : 0;
    while (x < 150) {
      let nm = names[k++ % names.length];
      if (side < 0 && x > -42 && x < -12 && !gls.__p) { nm = 'petrol'; gls.__p = 1; }
      const b = normalized(inst(gls[nm]));
      const w = b.userData.w;
      b.position.set(x + w / 2, 0, side * 8.35);
      if (side > 0) b.rotation.y = Math.PI;
      shadowify(b); scene.add(b);
      x += w + 0.6 + R() * 1.4;
    }
  }
  // lamps, trees
  const lamp = await loadGLB('lamp'), lamp2 = await loadGLB('lamp2'), tree = await loadGLB('tree');
  for (let x = -140; x <= 140; x += 14) {
    const l = inst(lamp2); l.position.set(x + 4, SIDEWALK_Y, 5.25); shadowify(l); scene.add(l);
    const l2 = inst(lamp); l2.position.set(x + 9, SIDEWALK_Y, -5.25); l2.rotation.y = 0; shadowify(l2); scene.add(l2);
  }
  const R2 = rng(5);
  for (let x = -140; x <= 140; x += 15) {
    if (Math.abs(x) > 12) { const t1 = inst(tree); t1.scale.setScalar(0.7 + R2() * 0.2); t1.position.set(x + R2() * 4, SIDEWALK_Y, 7.75); shadowify(t1); scene.add(t1); }
    const t2 = inst(tree); t2.scale.setScalar(0.85 + R2() * 0.3); t2.position.set(x + 6 + R2() * 4, SIDEWALK_Y, -7.3); shadowify(t2); scene.add(t2);
  }
  // market stall on the far pavement
  const stall = await loadGLB('stall');
  const s = normalized(inst(stall)); s.position.set(7.5, SIDEWALK_Y, -5.55); shadowify(s); scene.add(s);

  // traffic
  const defs = [
    ['car', 2.3, 1, 8.5, -30], ['van', 2.3, 1, 7.0, -95], ['pickup', 2.3, 1, 9.5, 40], ['car2', 2.3, 1, 6.0, 120],
    ['car', -2.3, -1, 8.0, 30], ['bus', -2.3, -1, 6.5, 80], ['car2', -2.3, -1, 9.0, -50], ['van', -2.3, -1, 7.5, 140]
  ];
  for (const [id, z, dir, v, x0] of defs) {
    const gl = await loadGLB(id);
    const o = inst(gl); const g = new THREE.Group(); g.add(o); shadowify(g); scene.add(g);
    let mixer = null, act = null;
    if (gl.animations.length) {
      mixer = new THREE.AnimationMixer(o);
      const clip = gl.animations.find(a => /roll/i.test(a.name));
      if (clip) { act = mixer.clipAction(clip); act.play(); }
    }
    g.rotation.y = dir > 0 ? Math.PI / 2 : -Math.PI / 2;
    movers.push(t => {
      const L = 300;
      let x = ((x0 + dir * v * t + 150) % L + L) % L - 150;
      g.position.set(x, 0, z);
      if (mixer && act) { act.time = (Math.abs(x) * 0.6) % act.getClip().duration; mixer.update(0); }
    });
  }
}

/* ---------- characters ---------- */
const ARKIT = {};
async function makeChar(id, seed) {
  const gl = await loadGLB(id);
  const root = new THREE.Group();
  const model = gl.scene; root.add(model);
  let face = null; const bones = {};
  model.traverse(o => {
    if (o.isBone) bones[o.name] = o;
    if (o.isMesh) { o.frustumCulled = false; o.castShadow = true; o.receiveShadow = false; if (o.morphTargetDictionary && o.morphTargetDictionary.jawOpen !== undefined) face = o; }
  });
  const mixer = new THREE.AnimationMixer(model);
  const acts = {};
  for (const n of ['Idle', 'Walk', 'Talk', 'Wave']) {
    const clip = THREE.AnimationClip.findByName(gl.animations, n);
    acts[n] = mixer.clipAction(clip); acts[n].play(); acts[n].setEffectiveWeight(0);
    acts[n]._dur = clip.duration;
  }
  scene.add(root);
  return {root, face, bones, mixer, acts, seed, rnd: rng(seed)};
}
function setMorph(ch, name, v) {
  const d = ch.face.morphTargetDictionary; const i = d[name];
  if (i !== undefined) ch.face.morphTargetInfluences[i] = clamp(ch.face.morphTargetInfluences[i] + v, 0, 1);
}
function rotateBoneWorld(bone, q) {
  const pq = new THREE.Quaternion(), wq = new THREE.Quaternion();
  bone.parent.getWorldQuaternion(pq); bone.getWorldQuaternion(wq);
  bone.quaternion.copy(pq.invert().multiply(q.clone().multiply(wq)));
}
const UP = new THREE.Vector3(0, 1, 0);

/* ---------- lipsync track (computed from the audio) ---------- */
let LIP = null;
function lipAt(t) {
  const f = t * LIP.fps; const i = Math.floor(f), a = f - i; const o = new Float32Array(8);
  if (i < 0 || i >= LIP.n - 1) return o;
  for (let c = 0; c < 8; c++) o[c] = lerp(LIP.d[i * 8 + c], LIP.d[(i + 1) * 8 + c], a) / 255;
  return o;
}
const NARR_SPEAK = [[0.0, 2.55], [6.55, 8.95]];
const STR_SPEAK = [[2.72, 6.45], [9.0, 19.9], [20.4, 22.0]];
const inRanges = (t, rs) => rs.some(([a, b]) => t >= a && t <= b);
const speakAmt = (t, rs, ramp = 0.25) => { let m = 0; for (const [a, b] of rs) m = Math.max(m, sstep((t - a) / ramp) * (1 - sstep((t - b) / ramp))); return m; };

/* ---------- moods -> blendshapes ---------- */
const M = {
  neutral: {},
  polite: {mouthSmileLeft: .2, mouthSmileRight: .2, browInnerUp: .16, eyeWideLeft: .06, eyeWideRight: .06},
  ask: {mouthSmileLeft: .12, mouthSmileRight: .12, browInnerUp: .4, browOuterUpLeft: .3, browOuterUpRight: .3, eyeWideLeft: .14, eyeWideRight: .14},
  listen: {mouthSmileLeft: .3, mouthSmileRight: .3, browInnerUp: .3, browOuterUpLeft: .15, eyeWideLeft: .1, eyeWideRight: .1},
  hurry: {browDownLeft: .8, browDownRight: .8, eyeSquintLeft: .3, eyeSquintRight: .3, mouthFrownLeft: .4, mouthFrownRight: .4, noseSneerLeft: .25, noseSneerRight: .25, mouthPressLeft: .12, mouthPressRight: .12, browInnerUp: .1},
  impatient: {browDownLeft: .5, browDownRight: .5, mouthPressLeft: .3, mouthPressRight: .3, mouthFrownLeft: .15, mouthFrownRight: .15, mouthShrugLower: .15, eyeSquintLeft: .1, eyeSquintRight: .1, mouthLeft: .1},
  surprised: {browInnerUp: .65, browOuterUpLeft: .55, browOuterUpRight: .55, eyeWideLeft: .55, eyeWideRight: .55, jawOpen: .12},
  weary: {browInnerUp: .5, browDownLeft: .15, browDownRight: .15, mouthFrownLeft: .38, mouthFrownRight: .38, eyeSquintLeft: .25, eyeSquintRight: .25, eyeLookDownLeft: .2, eyeLookDownRight: .2},
  chuckle: {mouthSmileLeft: .78, mouthSmileRight: .78, cheekSquintLeft: .6, cheekSquintRight: .6, eyeSquintLeft: .45, eyeSquintRight: .45, browOuterUpLeft: .2, browOuterUpRight: .2},
  excited: {browInnerUp: .35, browOuterUpLeft: .4, browOuterUpRight: .4, eyeWideLeft: .3, eyeWideRight: .3, mouthSmileLeft: .5, mouthSmileRight: .5, cheekSquintLeft: .2, cheekSquintRight: .2},
  intense: {browDownLeft: .22, browDownRight: .22, browInnerUp: .5, eyeWideLeft: .18, eyeWideRight: .18, mouthStretchLeft: .1, mouthStretchRight: .1, mouthSmileLeft: .12, mouthSmileRight: .12},
  farewell: {mouthSmileLeft: .38, mouthSmileRight: .38, browInnerUp: .22, eyeSquintLeft: .12, eyeSquintRight: .12, browOuterUpLeft: .15, browOuterUpRight: .15}
};
const NARR_MOOD = [[0, 'polite'], [2.6, 'polite'], [6.45, 'ask'], [8.95, 'listen'], [19.7, 'listen'], [20.5, 'polite']];
const STR_MOOD = [[0, 'hurry'], [2.2, 'hurry'], [6.4, 'impatient'], [8.95, 'impatient'], [9.1, 'surprised'], [10.8, 'surprised'], [11.1, 'weary'], [13.95, 'weary'],
  [14.2, 'chuckle'], [15.1, 'chuckle'], [15.4, 'excited'], [16.8, 'excited'], [17.05, 'intense'], [19.6, 'intense'], [19.95, 'weary'], [20.4, 'farewell'], [22.4, 'farewell']];
function moodAt(track, t) {
  const out = {};
  let i = 0; while (i < track.length - 1 && track[i + 1][0] <= t) i++;
  const a = track[i], b = track[Math.min(i + 1, track.length - 1)];
  const k = a === b ? 0 : sstep((t - a[0]) / Math.max(0.0001, Math.min(0.28, b[0] - a[0])) ) ;
  // cross-fade into the next mood only during the last 0.28 s before it starts
  const kk = a === b ? 0 : sstep((t - (b[0] - 0.28)) / 0.28);
  for (const [n, v] of Object.entries(M[a[1]])) out[n] = (out[n] || 0) + v * (1 - kk);
  for (const [n, v] of Object.entries(M[b[1]])) out[n] = (out[n] || 0) + v * kk;
  return out;
}
function blink(t, ch) {
  // deterministic blink schedule
  const per = 3.1 + (ch.seed % 7) * 0.12; const ph = ((t + ch.seed * 0.37) % per);
  const d = 0.17; if (ph > d) return 0;
  const k = ph / d; return Math.sin(k * Math.PI);
}

function applyFace(ch, t, speaking, partnerSpeak, mood, extra) {
  const f = ch.face; f.morphTargetInfluences.fill(0);
  for (const [n, v] of Object.entries(mood)) setMorph(ch, n, v);
  const b = blink(t, ch) * (1 - 0.0);
  setMorph(ch, 'eyeBlinkLeft', b); setMorph(ch, 'eyeBlinkRight', b);
  if (speaking > 0.01) {
    const L = lipAt(t); const s = speaking;
    const jaw = L[0] * 0.62;
    setMorph(ch, 'jawOpen', jaw * s);
    setMorph(ch, 'viseme_aa', L[1] * 0.75 * s); setMorph(ch, 'viseme_E', L[2] * 0.7 * s);
    setMorph(ch, 'viseme_I', L[3] * 0.6 * s); setMorph(ch, 'viseme_O', L[4] * 0.8 * s);
    setMorph(ch, 'viseme_U', L[5] * 0.8 * s); setMorph(ch, 'viseme_SS', L[6] * 0.7 * s);
    setMorph(ch, 'mouthFunnel', (L[4] + L[5]) * 0.3 * s); setMorph(ch, 'mouthPucker', L[5] * 0.3 * s);
    setMorph(ch, 'mouthStretchLeft', (L[2] + L[3]) * 0.18 * s); setMorph(ch, 'mouthStretchRight', (L[2] + L[3]) * 0.18 * s);
    setMorph(ch, 'mouthClose', L[7] * 0.55 * s);
    setMorph(ch, 'mouthPressLeft', L[7] * 0.12 * s); setMorph(ch, 'mouthPressRight', L[7] * 0.12 * s);
  } else {
    setMorph(ch, 'mouthClose', 0.08);
  }
  if (extra) extra(ch, t);
}

/* ---------- handheld mic prop ---------- */
function makeMic() {
  const g = new THREE.Group();
  const blk = new THREE.MeshStandardMaterial({color: 0x131313, roughness: 0.4, metalness: 0.35});
  const foam = new THREE.MeshStandardMaterial({color: 0x1d1d1f, roughness: 1, metalness: 0});
  const silver = new THREE.MeshStandardMaterial({color: 0xc3c8ce, roughness: 0.25, metalness: 0.9});
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.0155, 0.0135, 0.15, 20), blk); handle.position.y = -0.02; g.add(handle);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.0138, 0.0138, 0.01, 20), silver); cap.position.y = -0.098; g.add(cap);
  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.0245, 0.0185, 0.022, 24), silver); collar.position.y = 0.062; g.add(collar);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.036, 24, 18), foam); head.position.y = 0.098; head.scale.y = 1.12; g.add(head);
  g.traverse(n => { if (n.isMesh) { n.castShadow = true; n.receiveShadow = false; } });
  return g;
}
const MIC_HEAD = 0.098;      // grip centre -> centre of the foam ball

/* ---------- mouth position (found from the lip blendshape, in head-bone space) ---------- */
function findMouthLocal(ch) {
  ch.root.updateMatrixWorld(true);
  const m = ch.face, geo = m.geometry, pos = geo.attributes.position;
  const mt = geo.morphAttributes.position[m.morphTargetDictionary['mouthFunnel']];
  let mx = 0; const disp = new Float32Array(pos.count);
  for (let i = 0; i < pos.count; i++) { disp[i] = Math.hypot(mt.getX(i), mt.getY(i), mt.getZ(i)); mx = Math.max(mx, disp[i]); }
  const c = new THREE.Vector3(); let n = 0;
  for (let i = 0; i < pos.count; i++) if (disp[i] > mx * 0.45) { c.x += pos.getX(i); c.y += pos.getY(i); c.z += pos.getZ(i); n++; }
  c.divideScalar(Math.max(1, n));
  c.applyMatrix4(m.matrixWorld);
  const head = ch.bones.Head; head.updateMatrixWorld(true);
  return head.worldToLocal(c);
}
const mouthW = ch => ch.mouthLocal.clone().applyMatrix4(ch.bones.Head.matrixWorld);

/* ---------- arm IK + hand wrap ---------- */
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const wp = b => b.getWorldPosition(new THREE.Vector3());
function aimBone(bone, from, to) {
  const q = new THREE.Quaternion().setFromUnitVectors(from.clone().normalize(), to.clone().normalize());
  rotateBoneWorld(bone, q); bone.updateMatrixWorld(true);
}
function armIK(ch, side, T, pole) {
  const B = ch.bones, up = B[side + 'Arm'], fo = B[side + 'ForeArm'], ha = B[side + 'Hand'];
  ch.root.updateMatrixWorld(true);
  const S = wp(up), E0 = wp(fo), W0 = wp(ha);
  const a = S.distanceTo(E0), b = E0.distanceTo(W0);
  const toT = T.clone().sub(S); let d = toT.length(); const u = toT.clone().divideScalar(d || 1);
  const reach = d / (a + b);
  d = clamp(d, Math.abs(a - b) + 0.01, a + b - 0.004);
  const x = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  const p = pole.clone().sub(u.clone().multiplyScalar(pole.dot(u))).normalize();
  const E = S.clone().addScaledVector(u, x).addScaledVector(p, h);
  const Tc = S.clone().addScaledVector(u, d);
  aimBone(up, E0.clone().sub(S), E.clone().sub(S));
  const E1 = wp(fo), W1 = wp(ha);
  aimBone(fo, W1.clone().sub(E1), Tc.clone().sub(E1));
  return reach;
}
// tunables (can be changed from the console while testing: window.__tune)
const TUNE = window.__tune = {ks: 1, cs: -1, fdw: [0, 0, -1], palm: 0.5, noff: 0.0, curl: [1.0, 1.25, 0.9], thumb: 0.45, thumbAxis: 1, pole: [0.35, -1, -0.3], wristBack: 0.055};
function holdMic(ch, side, Mhead, a, fdLocalWant, mic) {
  const B = ch.bones, hand = B[side + 'Hand'];
  const yaw = ch.root.rotation.y;
  const rotY = v => v.clone().applyAxisAngle(UP, yaw);
  const fdWant = rotY(V3(...TUNE.fdw)).normalize();
  const G = Mhead.clone().addScaledVector(a, -MIC_HEAD);
  const Wt = G.clone().addScaledVector(fdWant, -TUNE.wristBack);
  const reach = armIK(ch, side, Wt, rotY(V3(...TUNE.pole)).normalize());
  const idx = B[side + 'HandIndex1'], mid = B[side + 'HandMiddle1'], pnk = B[side + 'HandPinky1'];
  ch.root.updateMatrixWorld(true);
  const kd = wp(idx).sub(wp(pnk)).normalize();
  aimBone(hand, kd, a.clone().multiplyScalar(TUNE.ks));
  let fd = wp(mid).sub(wp(hand)).normalize();
  const fp = fd.clone().addScaledVector(a, -fd.dot(a)).normalize();
  const tp = fdWant.clone().addScaledVector(a, -fdWant.dot(a)).normalize();
  const ang = Math.atan2(a.dot(fp.clone().cross(tp)), fp.dot(tp));
  rotateBoneWorld(hand, new THREE.Quaternion().setFromAxisAngle(a, ang)); hand.updateMatrixWorld(true);
  // fingers wrap round the handle
  const ax = a.clone().multiplyScalar(TUNE.cs);
  for (const f of ['Index', 'Middle', 'Ring', 'Pinky']) for (let j = 1; j <= 3; j++) {
    const bn = B[side + 'Hand' + f + j]; if (!bn) continue;
    rotateBoneWorld(bn, new THREE.Quaternion().setFromAxisAngle(ax, TUNE.curl[j - 1])); bn.updateMatrixWorld(true);
  }
  for (let j = 1; j <= 3; j++) {
    const bn = B[side + 'HandThumb' + j]; if (!bn) continue;
    rotateBoneWorld(bn, new THREE.Quaternion().setFromAxisAngle(ax.clone().multiplyScalar(TUNE.thumbAxis), TUNE.thumb)); bn.updateMatrixWorld(true);
  }
  fd = wp(mid).sub(wp(hand)).normalize();
  const P = wp(hand).addScaledVector(fd, wp(mid).distanceTo(wp(hand)) * TUNE.palm);
  mic.position.copy(P).addScaledVector(a, TUNE.noff);
  mic.quaternion.setFromUnitVectors(UP, a);
  return reach;
}

/* ---------- choreography ---------- */
const KZ = 5.0;                      // both stand at the kerb side of the pavement
const XN = -0.33, XS = 0.33;         // narrator left, stranger right (as the camera sees them)
function kf(tr, t) {
  if (t <= tr[0][0]) return tr[0][1];
  for (let i = 0; i < tr.length - 1; i++) { const [t0, v0] = tr[i], [t1, v1] = tr[i + 1]; if (t <= t1) return lerp(v0, v1, sstep((t - t0) / (t1 - t0))); }
  return tr[tr.length - 1][1];
}
function narrX(t) {
  const v0 = 1.5, x0 = -3.555, T1 = 1.5, TD = 1.3;
  if (t <= T1) return x0 + v0 * t;
  const s = Math.min(t - T1, TD), x1 = x0 + v0 * T1;
  return x1 + v0 * s - 0.5 * (v0 / TD) * s * s;
}
function strX(t) {
  const v0 = 1.3, x0 = -2.15, T1 = 1.5, TD = 0.815;
  if (t <= T1) return x0 + v0 * t;
  if (t < 20.45) { const s = Math.min(t - T1, TD), x1 = x0 + v0 * T1; return x1 + v0 * s - 0.5 * (v0 / TD) * s * s; }
  const s = t - 20.45, a = 1.7 / 0.8;
  return XS + (s < 0.8 ? 0.5 * a * s * s : 0.5 * a * 0.64 + 1.7 * (s - 0.8));
}
const vel = (f, t) => (f(t + 0.02) - f(t - 0.02)) / 0.04;
const YN = 0.28, YS = -0.22;
function narrYaw(t) {
  if (t < 2.3) return Math.PI / 2;
  if (t < 21.2) return lerp(Math.PI / 2, YN, sstep((t - 2.3) / 0.8));
  return lerp(YN, 1.15, sstep((t - 21.2) / 0.9));
}
function strYaw(t) {
  if (t < 1.9) return Math.PI / 2;
  if (t < 20.0) return lerp(Math.PI / 2, YS, sstep((t - 1.9) / 0.85));
  return lerp(YS, Math.PI / 2, sstep((t - 20.0) / 0.75));
}
const STRIDE = 1.28;
// 0 = mic at the narrator's mouth, 1 = at the stranger's mouth; REST = hangs in front of him
const SWING = [[0, 0], [2.5, 0], [2.95, 1], [6.2, 1], [6.58, 0], [8.7, 0], [9.1, 1], [20.5, 1]];
const REST = [[0, 0], [20.55, 0], [21.4, 1]];
// who each person looks at: 0 = camera, 1 = the other person
const GAZE_N = [[0, 0.5], [2.55, 0.5], [2.9, 1], [6.3, 1], [6.6, 0.4], [8.9, 0.4], [9.2, 1], [19.8, 1], [20.6, 0.6], [21.5, 0.3]];
const GAZE_S = [[0, 0.4], [2.2, 0.4], [2.75, 0.1], [6.4, 0.1], [6.7, 0.9], [8.9, 0.9], [9.2, 0.1], [13.0, 0.1], [13.5, 0.55], [14.1, 0.1], [19.6, 0.1], [20.0, 0.6], [20.6, 0.2]];

function poseChar(ch, t, kind) {
  const isN = kind === 'n';
  const xf = isN ? narrX : strX;
  const x = xf(t);
  ch.root.position.set(x, SIDEWALK_Y, KZ);
  ch.root.rotation.y = isN ? narrYaw(t) : strYaw(t);
  const sp = Math.abs(vel(xf, t));
  const walkW = sstep(sp / 0.55);
  const talkS = speakAmt(t, isN ? NARR_SPEAK : STR_SPEAK, 0.3);
  let waveW = 0;
  if (isN) waveW = sstep((t - 21.0) / 0.3) * 0.9;
  const remain = Math.max(0, 1 - walkW - waveW);
  const talkW = remain * talkS, idleW = remain - talkW;
  const dist = x - xf(0);
  const A = ch.acts;
  A.Walk.time = ((dist / STRIDE) * A.Walk._dur) % A.Walk._dur;
  A.Talk.time = ((t + (isN ? 0.6 : 2.4)) * 0.95) % A.Talk._dur;
  A.Idle.time = ((t + (isN ? 1.3 : 3.1)) % A.Idle._dur);
  A.Wave.time = clamp(t - 21.0, 0, A.Wave._dur - 0.01);
  A.Walk.setEffectiveWeight(walkW); A.Talk.setEffectiveWeight(talkW);
  A.Idle.setEffectiveWeight(idleW); A.Wave.setEffectiveWeight(waveW);
  ch.mixer.update(0);
  ch.root.updateMatrixWorld(true);
  return {x, sp, talkS, walkW};
}
function headLook(ch, tgt, walkW, t, nod) {
  const yaw = ch.root.rotation.y, p = ch.root.position;
  const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const want = Math.atan2(tgt.x - p.x, tgt.z - p.z);
  const rel = clamp(wrapPi(want - yaw), -0.95, 0.95) * (1 - walkW);
  const right = new THREE.Vector3(-Math.cos(yaw), 0, Math.sin(yaw));
  const apply = (bone, ya, pi, ro) => {
    if (!bone) return;
    const q = new THREE.Quaternion().setFromAxisAngle(UP, ya)
      .multiply(new THREE.Quaternion().setFromAxisAngle(right, -pi))
      .multiply(new THREE.Quaternion().setFromAxisAngle(fwd, ro));
    ch.root.updateMatrixWorld(true);
    rotateBoneWorld(bone, q);
  };
  apply(ch.bones.Neck, rel * 0.3, nod.pitch * 0.35, nod.roll * 0.4);
  apply(ch.bones.Head, rel * 0.55 + nod.yaw, nod.pitch * 0.65, nod.roll * 0.6);
}

/* ---------- camera: on the pavement, looking across the road ---------- */
const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 500);
const CY = 1.45;
const shots = [
  // wide: both walk in from the left, camera drifts along with them
  {t0: 0, t1: 2.72, f: (t, p) => ({pos: [lerp(-2.4, -0.1, sstep(t / 2.7)), CY, 7.6], look: [lerp(-2.4, 0.0, sstep(t / 2.7)), 1.2, KZ], fov: lerp(66, 54, sstep(t / 2.7))})},
  // stranger answers: push in, mic arm sweeps in from the left
  {t0: 2.72, t1: 6.5, f: (t, p) => ({pos: [lerp(0.15, 0.05, p), 1.5, lerp(7.2, 6.5, sstep(p))], look: [lerp(0.22, 0.4, p), 1.5, KZ], fov: lerp(46, 37, sstep(p))})},
  // narrator asks
  {t0: 6.5, t1: 9.0, f: (t, p) => ({pos: [lerp(0.15, 0.0, p), 1.5, lerp(6.8, 6.5, p)], look: [lerp(-0.2, -0.38, p), 1.5, KZ], fov: lerp(40, 36, p)})},
  // two-shot
  {t0: 9.0, t1: 11.3, f: (t, p) => ({pos: [lerp(0.0, 0.08, p), CY, 7.7], look: [0.0, 1.3, KZ], fov: 54})},
  // stranger close, a little lower
  {t0: 11.3, t1: 14.2, f: (t, p) => ({pos: [lerp(-0.28, -0.18, p), 1.36, 6.4], look: [0.4, 1.5, KZ], fov: lerp(32, 28, p)})},
  // medium two-shot
  {t0: 14.2, t1: 17.0, f: (t, p) => ({pos: [lerp(0.2, 0.05, p), 1.5, 7.2], look: [0.02, 1.38, KZ], fov: lerp(50, 47, p)})},
  // slow push-in on the stranger
  {t0: 17.0, t1: 19.75, f: (t, p) => ({pos: [lerp(-0.2, 0.0, p), 1.52, lerp(6.9, 6.3, p)], look: [0.4, 1.55, KZ], fov: lerp(36, 27, p)})},
  // wide: he leaves, narrator waves and turns to look for the next person
  {t0: 19.75, t1: DUR + 1, f: (t, p) => ({pos: [0.1, 1.42, 7.8], look: [lerp(0.0, 0.3, sstep((t - 19.9) / 2.4)), 1.25, KZ], fov: lerp(56, 63, sstep((t - 19.9) / 2.4))})}
];
function setCamera(t) {
  let s = shots[shots.length - 1];
  for (const sh of shots) if (t >= sh.t0 && t < sh.t1) { s = sh; break; }
  const p = clamp((t - s.t0) / (s.t1 - s.t0), 0, 1);
  const c = window.__co || s.f(t, p);
  const k = (a, b) => Math.sin(t * a + b) + 0.5 * Math.sin(t * a * 2.3 + b * 1.7);
  const sh = 0.008;
  camera.position.set(c.pos[0] + k(1.3, 0.2) * sh, c.pos[1] + k(1.7, 1.1) * sh * 0.8, c.pos[2] + k(1.1, 2.0) * sh);
  camera.fov = c.fov; camera.updateProjectionMatrix();
  camera.up.set(0, 1, 0);
  camera.lookAt(c.look[0] + k(0.9, 3) * 0.012, c.look[1] + k(1.2, 4) * 0.010, c.look[2]);
  camera.rotateZ(k(0.7, 5) * 0.003);
  camera.updateMatrixWorld(true);
}

/* ---------- per-frame ---------- */
let narr, strg, mic;
function micFrame(t) {
  const yN = narr.root.rotation.y, yS = strg.root.rotation.y;
  const fN = V3(Math.sin(yN), 0, Math.cos(yN)), fS = V3(Math.sin(yS), 0, Math.cos(yS));
  const mN = mouthW(narr), mS = mouthW(strg);
  const Mn = mN.clone().addScaledVector(fN, 0.085).add(V3(0.045, -0.062, 0));
  const Ms = mS.clone().addScaledVector(fS, 0.085).add(V3(-0.05, -0.062, 0));
  const Mr = narr.root.position.clone().add(V3(0.1, 1.08, 0.3).applyAxisAngle(UP, yN));
  const sw = kf(SWING, t), rs = kf(REST, t);
  const M = Mn.clone().lerp(Ms, sw).lerp(Mr, rs);
  const S = wp(narr.bones.LeftArm);
  const dirH = V3(M.x - S.x, 0, M.z - S.z).normalize();
  const a = dirH.multiplyScalar(0.45).add(V3(0, 0.88, 0)).addScaledVector(fN, 0.1).normalize();
  holdMic(narr, 'Left', M, a, null, mic);
}
function render(t) {
  t = clamp(t, 0, DUR);
  for (const m of movers) m(t);
  const pn = poseChar(narr, t, 'n'), ps = poseChar(strg, t, 's');
  setCamera(t);
  const nodN = {pitch: 0.05 * Math.sin(t * 1.3) + 0.04 * pn.talkS * Math.sin(t * 5.1), yaw: 0.03 * Math.sin(t * 0.8), roll: 0};
  let sPitch = 0.04 * Math.sin(t * 1.1) + 0.06 * ps.talkS * Math.sin(t * 4.3);
  let sYaw = 0.03 * Math.sin(t * 0.9), sRoll = 0.02 * Math.sin(t * 1.7);
  if (t > 3.0 && t < 6.4) { sPitch += 0.05 * Math.sin(t * 6.0); sYaw += 0.04 * Math.sin(t * 5.0); }
  if (t > 4.75 && t < 6.0) sPitch += 0.2 * sstep((t - 4.75) / 0.25) * (1 - sstep((t - 5.6) / 0.35));
  if (t > 14.28 && t < 15.05) { const w = Math.sin(t * 32); sPitch += 0.06 * Math.abs(w); sRoll += 0.05 * Math.sin(t * 11); }
  if (t > 11.2 && t < 11.9) sPitch += 0.12 * Math.sin(((t - 11.2) / 0.7) * Math.PI);
  if (t > 19.6 && t < 20.3) sPitch += 0.1 * Math.sin(((t - 19.6) / 0.7) * Math.PI);
  const hN = wp(narr.bones.Head), hS = wp(strg.bones.Head);
  const camP = camera.position;
  headLook(narr, camP.clone().lerp(hS, kf(GAZE_N, t)), pn.walkW, t, nodN);
  headLook(strg, camP.clone().lerp(hN, kf(GAZE_S, t)), ps.walkW, t, {pitch: sPitch, yaw: sYaw, roll: sRoll});
  narr.root.updateMatrixWorld(true); strg.root.updateMatrixWorld(true);
  micFrame(t);
  const nSpeak = speakAmt(t, NARR_SPEAK, 0.08), sSpeak = speakAmt(t, STR_SPEAK, 0.08);
  applyFace(narr, t, nSpeak, sSpeak, moodAt(NARR_MOOD, t));
  applyFace(strg, t, sSpeak, nSpeak, moodAt(STR_MOOD, t), (ch, tt) => {
    if (tt > 14.28 && tt < 15.05) { const o = 0.5 + 0.5 * Math.sin(tt * 32); setMorph(ch, 'jawOpen', 0.1 * o); setMorph(ch, 'mouthSmileLeft', 0.12 * o); setMorph(ch, 'mouthSmileRight', 0.12 * o); }
    if (tt > 11.2 && tt < 11.85) { const k = Math.sin(((tt - 11.2) / 0.65) * Math.PI); setMorph(ch, 'cheekPuff', 0.5 * k); setMorph(ch, 'mouthFunnel', 0.25 * k); }
    if (tt > 4.75 && tt < 6.0) { const k = sstep((tt - 4.75) / 0.25) * (1 - sstep((tt - 5.6) / 0.35)); setMorph(ch, 'eyeLookDownLeft', 0.45 * k); setMorph(ch, 'eyeLookDownRight', 0.45 * k); }
  });
  sun.target.position.set(0, 0, 6); sun.position.set(6, 22, 16);
  renderer.render(scene, camera);
}


/* ---------- player ---------- */
let actx = null, adest = null, abuf = null, asrc = null;
let playing = false, tNow = 0, clockStart = 0, startT = 0;
function stopSrc() { if (asrc) { try { asrc.onended = null; asrc.stop(); } catch (e) {} try { asrc.disconnect(); } catch (e) {} asrc = null; } }
function startSrc(off) {
  stopSrc();
  if (!abuf || off >= abuf.duration - 0.02) return;
  asrc = actx.createBufferSource(); asrc.buffer = abuf;
  asrc.connect(actx.destination); asrc.connect(adest);
  asrc.start(0, off);
}
function fmt(t) { const m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ':' + String(s).padStart(2, '0'); }
function play() {
  if (tNow >= DUR - 0.05) tNow = 0;
  actx.resume(); startSrc(tNow);
  startT = tNow; clockStart = performance.now(); playing = true; $('pp').innerHTML = '&#10074;&#10074;';
}
function pause() { playing = false; stopSrc(); $('pp').innerHTML = '&#9654;'; }
function seek(t) { tNow = clamp(t, 0, DUR); if (playing) { startT = tNow; clockStart = performance.now(); startSrc(tNow); } render(tNow); updateUI(); }
function updateUI() { $('sl').value = Math.round(tNow / DUR * 10000); $('tl').textContent = fmt(tNow) + ' / ' + fmt(DUR); }
function loop() {
  if (playing) {
    tNow = startT + (performance.now() - clockStart) / 1000;
    if (tNow >= DUR) { tNow = DUR; pause(); if (recorder) stopRec(); }
    render(tNow); updateUI();
  }
  requestAnimationFrame(loop);
}
let recorder = null, chunks = [];
function startRec() {
  const vs = cv.captureStream(30);
  const stream = new MediaStream([...vs.getVideoTracks(), ...adest.stream.getAudioTracks()]);
  const types = ['video/mp4;codecs=avc1.42E01E,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'];
  const mt = types.find(x => MediaRecorder.isTypeSupported(x)) || '';
  recorder = new MediaRecorder(stream, {mimeType: mt, videoBitsPerSecond: 12e6});
  chunks = []; recorder.ondataavailable = e => e.data.size && chunks.push(e.data);
  recorder.onstop = () => {
    const blob = new Blob(chunks, {type: recorder.mimeType}); const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'ai_street_interview_v2.' + (recorder.mimeType.includes('mp4') ? 'mp4' : 'webm'); a.click(); recorder = null; $('rc').textContent = '\u23FA Record video';
  };
  recorder.start(); $('rc').textContent = '\u23F9 Recording…'; seek(0); play();
}
function stopRec() { if (recorder && recorder.state !== 'inactive') recorder.stop(); }

/* ---------- boot ---------- */
(async function () {
  try {
    const lip = JSON.parse($('lip').textContent);
    const bin = atob(lip.b64); const d = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) d[i] = bin.charCodeAt(i);
    LIP = {fps: lip.fps, n: lip.n, d};
    const ab = await assetBytes('voice');
    actx = new (window.AudioContext || window.webkitAudioContext)();
    adest = actx.createMediaStreamDestination();
    abuf = await actx.decodeAudioData(ab.slice(0));
    window.__actx = actx; window.__audioInfo = {dur: abuf.duration, ch: abuf.numberOfChannels, sr: abuf.sampleRate};
    await buildStreet();
    narr = await makeChar('narrator', 11);
    strg = await makeChar('npc', 23);
    narr.mouthLocal = findMouthLocal(narr); strg.mouthLocal = findMouthLocal(strg);
    mic = makeMic(); scene.add(mic);
    $('ld').style.display = 'none';
    render(0); updateUI();
    $('pp').onclick = () => playing ? pause() : play();
    $('sl').oninput = e => seek(+e.target.value / 10000 * DUR);
    $('rc').onclick = () => recorder ? stopRec() : startRec();
    cv.onclick = () => $('pp').onclick();
    window.__dbg = {at: t => { render(t); return t; }, ready: true};
    window.__ready = true;
    loop();
  } catch (e) { $('ld').textContent = 'Error: ' + e.message; console.error(e); window.__err = String(e && e.stack || e); }
})();
