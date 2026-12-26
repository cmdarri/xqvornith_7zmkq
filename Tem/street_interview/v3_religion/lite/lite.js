import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';

const W = 1080, H = 1920, DUR = 24.0;   // audio is 23.41 s, +0.6 s held end frame
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const wrapPi = a => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/* ---------- asset loading: you import the original .glb files yourself (nothing is embedded or compressed) ---------- */
const embedded = id => { const el = $('a_' + id); const bin = atob(el.textContent.trim()); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u.buffer; };
const FILES = {};
const PREFIX = {
  narrator: 'narrator_old_man', npc1: 'M033_', npc2: 'M043_', npc3: 'M035_', npc4: 'M032_', npc5: 'M046_', mic: 'M151_',
  road: 'M131_', terrace: 'M115_', shop: 'M107_', apt: 'M102_', house: 'M121_', cottage: 'M108_', petrol: 'M114_',
  lamp: 'M053_', lamp2: 'M070_', oak: 'M133_', oak_lod: 'M134_', stall: 'M056_',
  car: 'M079_', car2: 'M088_', van: 'M097_', pickup: 'M082_', bus: 'M080_'
};
const REQUIRED = ['narrator', 'npc1', 'npc2', 'npc3', 'npc4', 'npc5'];
const loader = new GLTFLoader();
const gltfCache = {};
async function loadGLB(id) {
  if (!FILES[id]) return null;
  if (!gltfCache[id]) {
    const buf = await FILES[id].arrayBuffer();
    const g = await new Promise((res, rej) => loader.parse(buf, '', res, rej));
    const kill = [];
    g.scene.traverse(o => {
      const mats = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
      if (o.isLight || /^(COL_|UCX_|TRIGGER_|collider|interact_)|-colonly$/i.test(o.name) || mats.some(m => /collider/i.test(m.name || ''))) kill.push(o);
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
const LOCS = [-59, -17, 25, 53, 95];       // x of the five interview spots (jump cuts move the pair along the street)
async function buildStreet() {
  const road = await loadGLB('road');
  if (!road) { const rd = new THREE.Mesh(new THREE.PlaneGeometry(900, 9), new THREE.MeshStandardMaterial({color: 0x3b3d42, roughness: 1})); rd.rotation.x = -Math.PI / 2; rd.position.y = 0.01; rd.receiveShadow = true; scene.add(rd); }
  else for (let i = -7; i <= 7; i++) {
    const r = inst(road); r.rotation.y = -Math.PI / 2; r.position.set(i * 20, 0, 0);
    shadowify(r, false, true); scene.add(r);
  }
  // buildings, both sides
  const names = ['terrace', 'shop', 'apt', 'house', 'cottage', 'shop', 'terrace', 'apt', 'house'];
  const gls = {}; for (const n of new Set([...names, 'petrol'])) { const g0 = await loadGLB(n); if (g0) gls[n] = g0; }
  const haveB = Object.keys(gls).filter(n => n !== 'petrol');
  if (haveB.length) for (const side of [-1, 1]) {
    const R = rng(side > 0 ? 7 : 19);
    let x = -150 - R() * 6;
    let k = side > 0 ? 3 : 0;
    while (x < 150) {
      let nm = names[k++ % names.length];
      if (!gls[nm]) nm = haveB[k % haveB.length];
      if (side < 0 && x > -42 && x < -12 && !gls.__p && gls.petrol) { nm = 'petrol'; gls.__p = 1; }
      const b = normalized(inst(gls[nm]));
      const w = b.userData.w;
      b.position.set(x + w / 2, 0, side * 8.35);
      if (side > 0) b.rotation.y = Math.PI;
      shadowify(b); scene.add(b);
      x += w + 0.6 + R() * 1.4;
    }
  }
  // lamps + real oak trees from fraz-world-assets (M133 full, M134 lod1 for the far ones)
  const lamp = await loadGLB('lamp'), lamp2 = await loadGLB('lamp2'), oak = await loadGLB('oak'), oakLod = await loadGLB('oak_lod');
  if (lamp && lamp2) for (let x = -140; x <= 140; x += 14) {
    const l = inst(lamp2); l.position.set(x + 4, SIDEWALK_Y, 5.25); shadowify(l); scene.add(l);
    const l2 = inst(lamp); l2.position.set(x + 9, SIDEWALK_Y, -5.25); l2.rotation.y = 0; shadowify(l2); scene.add(l2);
  }
  const OAK_H = 12.27;                       // height of M133 at scale 1
  const nearAny = x => LOCS.some(l => Math.abs(x - l) < 20);
  const putOak = (x, z, h, rot) => {
    const pick = nearAny(x) ? (oak || oakLod) : (oakLod || oak); if (!pick) return;
    const o = inst(pick); o.scale.setScalar(h / OAK_H); o.rotation.y = rot;
    o.position.set(x, SIDEWALK_Y, z); shadowify(o); scene.add(o);
  };
  const R2 = rng(5);
  for (let x = -140; x <= 140; x += 15) {
    putOak(x + 6 + R2() * 4, -7.3, 7.2 + R2() * 2.2, R2() * 6.28);
    if (Math.abs(x) > 12 && !nearAny(x)) putOak(x + R2() * 4, 8.2, 6.5 + R2() * 1.5, R2() * 6.28);
  }
  // hero oaks behind each interview spot (so the real tree is always in frame)
  for (const [i, l] of LOCS.entries()) putOak(l + [2.2, -2.8, 2.6, -2.4, 2.4][i], -6.1, 8.6, i * 1.7);
  // market stall on the far pavement
  const stall = await loadGLB('stall');
  if (stall) { const s = normalized(inst(stall)); s.position.set(7.5, SIDEWALK_Y, -5.55); shadowify(s); scene.add(s); }

  // traffic
  const defs = [
    ['car', 2.3, 1, 8.5, -30], ['van', 2.3, 1, 7.0, -95], ['pickup', 2.3, 1, 9.5, 40], ['car2', 2.3, 1, 6.0, 120],
    ['car', -2.3, -1, 8.0, 30], ['bus', -2.3, -1, 6.5, 80], ['car2', -2.3, -1, 9.0, -50], ['van', -2.3, -1, 7.5, 140]
  ];
  for (const [id, z, dir, v, x0] of defs) {
    const gl = await loadGLB(id); if (!gl) continue;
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
  const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = b.quaternion.clone();
  scene.add(root);
  return {root, face, bones, mixer, acts, seed, rnd: rng(seed), id, rest};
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
const NARR_SPEAK = [[0.09, 1.36], [3.34, 6.38]];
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

Object.assign(M, {
  casual: {mouthSmileLeft: .22, mouthSmileRight: .22, browInnerUp: .12, cheekSquintLeft: .05, cheekSquintRight: .05},
  thoughtful: {browInnerUp: .5, browOuterUpLeft: .12, mouthPressLeft: .15, mouthPressRight: .15, mouthShrugLower: .18, eyeLookUpLeft: .28, eyeLookUpRight: .28, eyeLookInLeft: .1, eyeLookOutRight: .1, mouthLeft: .08},
  deadpan: {browDownLeft: .1, browDownRight: .1, mouthPressLeft: .12, mouthPressRight: .12, mouthShrugLower: .1, eyeSquintLeft: .08, eyeSquintRight: .08},
  pause: {browInnerUp: .3, mouthPressLeft: .22, mouthPressRight: .22, eyeLookDownLeft: .35, eyeLookDownRight: .35, mouthLeft: .1},
  smirk: {mouthSmileLeft: .5, mouthSmileRight: .32, cheekSquintLeft: .3, cheekSquintRight: .2, eyeSquintLeft: .18, eyeSquintRight: .12, browOuterUpLeft: .18}
});
const NARR_MOOD = [[0, 'polite'], [1.4, 'polite'], [3.2, 'ask'], [6.5, 'listen'], [23.0, 'listen'], [23.35, 'farewell']];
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

/* ---------- the real 3D mic (GLB: M151 handheld reporter mic with foam windscreen + CmDarri flag) ---------- */
const MIC_HEAD = 0.134;      // grip centre -> centre of the foam head (the GLB's origin is the grip centre)
async function makeMic() {
  const gl = await loadGLB('mic');
  const g = new THREE.Group();
  if (gl) g.add(inst(gl));
  else {
    const blk = new THREE.MeshStandardMaterial({color: 0x15161a, roughness: 0.6});
    const h = new THREE.Mesh(new THREE.CylinderGeometry(0.0135, 0.0125, 0.2, 24), blk); h.position.y = 0.0; g.add(h);
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.038, 24, 16), blk); b.position.y = 0.134; g.add(b);
  }
  g.traverse(n => { if (n.isMesh) { n.castShadow = true; n.receiveShadow = false; } });
  return g;
}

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

/* ---------- the five interviews (jump cuts: the pair moves to a new spot on the street each time) ---------- */
const KZ = 5.0;                      // both stand at the kerb side of the pavement
const XN = -0.33;                    // narrator left of the spot centre, interviewee right
const YN = 0.28;
const SEG = [
  {t0: 0,     t1: 10.45, loc: 0, npc: 0},
  {t0: 10.45, t1: 13.95, loc: 1, npc: 1},
  {t0: 13.95, t1: 16.65, loc: 2, npc: 2},
  {t0: 16.65, t1: 22.0,  loc: 3, npc: 3},
  {t0: 22.0,  t1: 999,   loc: 4, npc: 4}
];
const segAt = t => SEG.find(s => t >= s.t0 && t < s.t1) || SEG[SEG.length - 1];
// id = embedded GLB from fraz-world-assets. speak = when that voice is talking (from the audio).
// fx = head bumps [t0, t1, pitch, yaw, roll]; shake = [t0, t1, amount] (small head shake)
const NPCS = [
  {id: 'npc1', who: 'Hunyuan AI', seed: 23, dx: 0.34, yaw: -0.22, speak: [[1.73, 3.02], [6.76, 10.28]],
   mood: [[0, 'listen'], [1.45, 'casual'], [3.05, 'listen'], [6.3, 'thoughtful'], [8.75, 'deadpan'], [10.4, 'deadpan']],
   gaze: [[0, 0.7], [1.7, 0.35], [3.1, 0.9], [6.4, 0.3], [8.7, 0.75]],
   fx: [[6.3, 8.7, -0.07, 0.0, 0.08]], shake: [[8.95, 10.3, 0.05]]},
  {id: 'npc2', who: 'Nova Micro 1.0', seed: 37, dx: 0.32, yaw: -0.2, speak: [[10.56, 13.68]],
   mood: [[10.4, 'casual'], [12.5, 'casual'], [12.7, 'smirk'], [13.9, 'smirk']],
   gaze: [[10.4, 0.5], [12.5, 0.8], [13.0, 0.35]],
   fx: [[12.6, 13.7, 0.09, 0.0, 0.0]], shake: []},
  {id: 'npc3', who: 'Chatbox AI', seed: 41, dx: 0.35, yaw: -0.3, speak: [[14.24, 16.4]],
   mood: [[13.9, 'thoughtful'], [15.7, 'thoughtful'], [16.0, 'casual'], [16.6, 'casual']],
   gaze: [[13.9, 0.45], [15.0, 0.15], [15.8, 0.6]],
   fx: [[14.0, 15.4, -0.06, -0.05, 0.07]], shake: []},
  {id: 'npc4', who: 'Teamily AI', seed: 53, dx: 0.33, yaw: -0.18, speak: [[16.91, 21.6]],
   mood: [[16.6, 'listen'], [16.85, 'casual'], [19.3, 'smirk'], [21.7, 'smirk'], [22.0, 'smirk']],
   gaze: [[16.6, 0.7], [17.0, 0.35], [18.9, 0.7], [20.3, 0.3]],
   fx: [[19.2, 19.9, 0.07, 0.0, 0.0]], shake: []},
  {id: 'npc5', who: 'Claude Haiku 5.5', seed: 61, dx: 0.32, yaw: -0.26, speak: [[22.44, 23.02]],
   mood: [[22.0, 'pause'], [22.38, 'pause'], [22.52, 'smirk'], [24.0, 'smirk']],
   gaze: [[22.0, 0.15], [22.4, 0.85], [23.0, 0.4]],
   fx: [[22.0, 22.42, 0.1, 0.05, 0.04], [22.45, 23.3, -0.04, 0.0, -0.04]], shake: []}
];
function kf(tr, t) {
  if (t <= tr[0][0]) return tr[0][1];
  for (let i = 0; i < tr.length - 1; i++) { const [t0, v0] = tr[i], [t1, v1] = tr[i + 1]; if (t <= t1) return lerp(v0, v1, sstep((t - t0) / (t1 - t0))); }
  return tr[tr.length - 1][1];
}

const bump = (t, t0, t1) => t > t0 && t < t1 ? Math.sin(((t - t0) / (t1 - t0)) * Math.PI) : 0;
// 0 = mic at the narrator's mouth, 1 = at the interviewee's mouth; REST = hangs in front of him
const SWING = [[0, 0], [1.36, 0], [1.72, 1], [3.1, 1], [3.3, 0], [6.4, 0], [6.7, 1], [24, 1]];
const REST = [[0, 0], [23.3, 0], [23.95, 1]];
// who each person looks at: 0 = camera, 1 = the other person
const GAZE_N = [[0, 0.1], [0.9, 0.15], [1.45, 1], [3.0, 1], [6.5, 1], [22.9, 0.9], [23.3, 0.2]];

function poseChar(ch, t, x, yaw, talkS) {
  ch.root.position.set(x, SIDEWALK_Y, KZ);
  ch.root.rotation.y = yaw;
  const A = ch.acts;
  A.Talk.time = ((t + ch.seed * 0.13) * 0.95) % A.Talk._dur;
  A.Idle.time = (t + ch.seed * 0.21) % A.Idle._dur;
  A.Talk.setEffectiveWeight(talkS); A.Idle.setEffectiveWeight(1 - talkS);
  A.Walk.setEffectiveWeight(0); A.Wave.setEffectiveWeight(0);
  ch.mixer.update(0);
  ch.root.updateMatrixWorld(true);
}
function headLook(ch, tgt, t, nod) {
  const yaw = ch.root.rotation.y, p = ch.root.position;
  const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const want = Math.atan2(tgt.x - p.x, tgt.z - p.z);
  const rel = clamp(wrapPi(want - yaw), -0.6, 0.6);
  const right = new THREE.Vector3(-Math.cos(yaw), 0, Math.sin(yaw));
  for (const n of ['Neck', 'Head']) if (ch.bones[n]) ch.bones[n].quaternion.copy(ch.rest[n]);   // drop the clip's head motion
  const apply = (bone, ya, pi, ro) => {
    if (!bone) return;
    const q = new THREE.Quaternion().setFromAxisAngle(UP, ya)
      .multiply(new THREE.Quaternion().setFromAxisAngle(right, -pi))
      .multiply(new THREE.Quaternion().setFromAxisAngle(fwd, ro));
    ch.root.updateMatrixWorld(true);
    rotateBoneWorld(bone, q);
  };
  apply(ch.bones.Neck, rel * 0.35, nod.pitch * 0.4, nod.roll * 0.4);
  apply(ch.bones.Head, rel * 0.5 + nod.yaw, nod.pitch * 0.6, nod.roll * 0.6);
}

/* ---------- street-boy body language: slouch, weight shift, hands in pockets, loose talking hands ---------- */
function body(ch, t, talkS) {
  const yaw = ch.root.rotation.y, B = ch.bones, ph = ch.seed;
  const rightW = V3(Math.cos(yaw), 0, -Math.sin(yaw)), fwdW = V3(Math.sin(yaw), 0, Math.cos(yaw));
  const lean = 0.05 + 0.025 * Math.sin(t * 0.31 + ph * 2) + 0.03 * talkS * Math.sin(t * 2.3 + ph);   // slouch back
  const sway = 0.04 * Math.sin(t * 0.43 + ph) + 0.015 * talkS * Math.sin(t * 1.7 + ph);             // weight shift
  ch.root.updateMatrixWorld(true);
  for (const n of ['Spine', 'Spine1', 'Spine2']) {
    if (!B[n]) continue;
    const q = new THREE.Quaternion().setFromAxisAngle(rightW, -lean / 3 * (TUNE.leanSign || 1)).multiply(new THREE.Quaternion().setFromAxisAngle(fwdW, sway / 3));
    rotateBoneWorld(B[n], q); B[n].updateMatrixWorld(true);
  }
}
const HK = (s, t, amp, ph, hy) => ({
  pocket: {p: [s * 0.21, 0.86, 0.07], pole: [s * 0.7, -0.5, -0.8], tw: 0, curl: 1.0, sh: 0},
  hang:   {p: [s * 0.24, 0.80, 0.04], pole: [s * 0.5, -1, -0.3], tw: s * 0.2, curl: 0.4, sh: 0},
  beat:   {p: [s * (0.30 + 0.04 * Math.sin(t * 3.1 + ph)), 1.06 + 0.13 * amp + 0.03 * Math.sin(t * 5.3 + ph), 0.28 + 0.08 * Math.sin(t * 2.3 + ph * 2)], pole: [s * 0.5, -1, -0.3], tw: s * 0.5, curl: 0.3 + 0.12 * Math.sin(t * 2 + ph), sh: 0},
  flick:  {p: [s * (0.34 + 0.12 * Math.sin(t * 7 + ph)), 1.12 + 0.09 * Math.sin(t * 7 + 1 + ph), 0.34], pole: [s * 0.6, -1, -0.2], tw: s * 1.0, curl: 0.25, sh: 0},
  wide:   {p: [s * (0.5 + 0.06 * Math.sin(t * 4 + ph)), 1.08 + 0.14 * amp, 0.30], pole: [s * 0.9, -0.4, 0], tw: s * 0.9, curl: 0.2, sh: 0.05},
  shrug:  {p: [s * 0.44, 1.0 + 0.02 * Math.sin(t * 3 + ph), 0.3], pole: [s * 0.9, -0.4, 0], tw: s * 1.2, curl: 0.15, sh: 0.14},
  chin:   {p: [s * 0.03, hy - 0.11, 0.11], pole: [s * 0.6, -0.6, 0.3], tw: s * 0.3, curl: 0.7, sh: 0}
});
function handParams(tr, s, t, amp, ph, hy) {
  let i = 0; while (i < tr.length - 1 && tr[i + 1][0] <= t) i++;
  const cur = HK(s, t, amp, ph, hy)[tr[i][1]];
  if (i === 0) return cur;
  const prev = HK(s, t, amp, ph, hy)[tr[i - 1][1]], w = sstep((t - tr[i][0]) / 0.4);
  const m = (a, b) => a.map((v, j) => lerp(b[j], v, w));
  return {p: m(cur.p, prev.p), pole: m(cur.pole, prev.pole), tw: lerp(prev.tw, cur.tw, w), curl: lerp(prev.curl, cur.curl, w), sh: lerp(prev.sh, cur.sh, w)};
}
function setHand(ch, side, P, k) {
  const B = ch.bones, yaw = ch.root.rotation.y;
  const T = ch.root.position.clone().add(V3(P.p[0] * k, P.p[1] * k, P.p[2] * k).applyAxisAngle(UP, yaw));
  armIK(ch, side, T, V3(...P.pole).applyAxisAngle(UP, yaw).normalize());
  const hand = B[side + 'Hand'], fo = B[side + 'ForeArm'];
  ch.root.updateMatrixWorld(true);
  const axis = wp(hand).sub(wp(fo)).normalize();
  rotateBoneWorld(hand, new THREE.Quaternion().setFromAxisAngle(axis, P.tw * (TUNE.twistSign || 1))); hand.updateMatrixWorld(true);
  const kd = wp(B[side + 'HandIndex1']).sub(wp(B[side + 'HandPinky1'])).normalize().multiplyScalar(-1);
  const wj = [1, 1.1, 0.8];
  for (const [fi, f] of ['Index', 'Middle', 'Ring', 'Pinky'].entries()) for (let j = 1; j <= 3; j++) {
    const bn = B[side + 'Hand' + f + j]; if (!bn) continue;
    rotateBoneWorld(bn, new THREE.Quaternion().setFromAxisAngle(kd, P.curl * wj[j - 1] * (1 + 0.12 * fi))); bn.updateMatrixWorld(true);
  }
  for (let j = 1; j <= 3; j++) { const bn = B[side + 'HandThumb' + j]; if (!bn) continue; rotateBoneWorld(bn, new THREE.Quaternion().setFromAxisAngle(kd, P.curl * 0.45)); bn.updateMatrixWorld(true); }
}
function handsFor(ch, t, talkS, hands, sides) {
  ch.root.updateMatrixWorld(true);
  const hy = (wp(ch.bones.Head).y - ch.root.position.y);
  const k = clamp(hy / 1.58, 0.9, 1.2), amp = clamp(lipAt(t)[0] * 1.4, 0, 1) * talkS;
  const Ps = {};
  for (const side of sides) {
    const s = side === 'Left' ? 1 : -1, ph = ch.seed + (s > 0 ? 0 : 2.1);
    Ps[side] = handParams(hands[side[0]], s, t, amp, ph, hy / k);
    const sh = ch.bones[side + 'Shoulder'];
    if (sh && Ps[side].sh) { rotateBoneWorld(sh, new THREE.Quaternion().setFromAxisAngle(V3(Math.sin(ch.root.rotation.y), 0, Math.cos(ch.root.rotation.y)), s * Ps[side].sh)); sh.updateMatrixWorld(true); }
  }
  for (const side of sides) setHand(ch, side, Ps[side], k);
}
const HANDS_N = {R: [[0, 'pocket'], [0.1, 'beat'], [1.4, 'pocket'], [3.35, 'beat'], [4.9, 'flick'], [6.4, 'pocket']]};
NPCS[0].hands = {L: [[0, 'pocket'], [1.7, 'beat'], [3.05, 'pocket'], [6.9, 'shrug'], [8.5, 'beat'], [10.3, 'pocket']], R: [[0, 'pocket']]};
NPCS[1].hands = {L: [[10.4, 'pocket'], [10.7, 'beat'], [12.5, 'flick'], [13.7, 'pocket']], R: [[10.4, 'pocket']]};
NPCS[2].hands = {L: [[13.9, 'chin'], [15.3, 'shrug'], [16.5, 'pocket']], R: [[13.9, 'pocket']]};
NPCS[3].hands = {L: [[16.6, 'pocket'], [17.0, 'beat'], [19.8, 'wide'], [21.6, 'pocket']], R: [[16.6, 'pocket']]};
NPCS[4].hands = {L: [[22.0, 'chin'], [22.45, 'shrug'], [23.15, 'pocket']], R: [[22.0, 'pocket']]};

/* ---------- camera: on the pavement, looking across the road. x values are relative to the spot ---------- */
const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 500);
const CY = 1.45;
const FOV = 54, LY = 1.05;
// every shot is a two-shot: both people, head to knees, at all times. Only angle, height and slow push change.
const two = (x0, x1, y, d0, d1) => (t, p) => ({pos: [lerp(x0, x1, p), y - 0.2, KZ + lerp(d0, d1, sstep(p))], look: [0.0, LY, KZ], fov: FOV});
const shots = [
  {t0: 0,     t1: 3.3,   f: two(-0.10, 0.10, 1.45, 3.7, 3.3)},
  {t0: 3.3,   t1: 6.55,  f: two(-0.45, -0.30, 1.30, 3.3, 3.15)},
  {t0: 6.55,  t1: 10.45, f: two(0.50, 0.30, 1.45, 3.45, 3.2)},
  {t0: 10.45, t1: 13.95, f: two(0.10, -0.10, 1.50, 3.5, 3.25)},
  {t0: 13.95, t1: 16.65, f: two(-0.25, -0.10, 1.30, 3.3, 3.15)},
  {t0: 16.65, t1: 19.3,  f: two(0.30, 0.15, 1.55, 3.6, 3.4)},
  {t0: 19.3,  t1: 22.0,  f: two(-0.35, -0.20, 1.35, 3.4, 3.2)},
  {t0: 22.0,  t1: 999,   f: (t, p) => two(0.0, 0.0, 1.40, 3.3, 3.05)(t, clamp((t - 22) / 2, 0, 1))}
];
function setCamera(t, X0) {
  let s = shots[shots.length - 1];
  for (const sh of shots) if (t >= sh.t0 && t < sh.t1) { s = sh; break; }
  const p = clamp((t - s.t0) / (Math.min(s.t1, DUR) - s.t0), 0, 1);
  const c0 = s.f(t, p);
  const c = window.__co ? {pos: window.__co.pos.map((v, i) => i === 0 ? v - X0 : v), look: window.__co.look.map((v, i) => i === 0 ? v - X0 : v), fov: window.__co.fov} : c0;
  const k = (a, b) => Math.sin(t * a + b) + 0.5 * Math.sin(t * a * 2.3 + b * 1.7);
  const sh = 0.008;
  camera.position.set(X0 + c.pos[0] + k(1.3, 0.2) * sh, c.pos[1] + k(1.7, 1.1) * sh * 0.8, c.pos[2] + k(1.1, 2.0) * sh);
  camera.fov = c.fov; camera.updateProjectionMatrix();
  camera.up.set(0, 1, 0);
  camera.lookAt(X0 + c.look[0] + k(0.9, 3) * 0.012, c.look[1] + k(1.2, 4) * 0.010, c.look[2]);
  camera.rotateZ(k(0.7, 5) * 0.003);
  camera.updateMatrixWorld(true);
}

/* ---------- per-frame ---------- */
let narr, npcs = [], mic;
function micFrame(t, strg) {
  const yN = narr.root.rotation.y, yS = strg.root.rotation.y;
  const fN = V3(Math.sin(yN), 0, Math.cos(yN)), fS = V3(Math.sin(yS), 0, Math.cos(yS));
  const mN = mouthW(narr), mS = mouthW(strg);
  const Mn = mN.clone().addScaledVector(fN, 0.085).add(V3(0.045, -0.05, 0));
  const Ms = mS.clone().addScaledVector(fS, 0.085).add(V3(-0.05, -0.05, 0));
  const Mr = narr.root.position.clone().add(V3(0.1, 1.08, 0.3).applyAxisAngle(UP, yN));
  const sw = kf(SWING, t), rs = kf(REST, t);
  const M = Mn.clone().lerp(Ms, sw).lerp(Mr, rs);
  const S = wp(narr.bones.LeftArm);
  const dirH = V3(M.x - S.x, 0, M.z - S.z).normalize();
  const a = dirH.multiplyScalar(0.45).add(V3(0, 0.88, 0)).addScaledVector(fN, 0.1).normalize();
  holdMic(narr, 'Left', M, a, null, mic);
}
let curSeg = -1;
function render(t) {
  t = clamp(t, 0, DUR);
  const seg = segAt(t), X0 = LOCS[seg.loc], def = NPCS[seg.npc], strg = npcs[seg.npc];
  npcs.forEach((c, i) => { c.root.visible = i === seg.npc; });       // only the narrator + the person talking are in the scene
  for (const m of movers) m(t);
  const nSp = speakAmt(t, NARR_SPEAK, 0.3), sSp = speakAmt(t, def.speak, 0.3);
  poseChar(narr, t, X0 + XN, YN, nSp);
  poseChar(strg, t, X0 + def.dx, def.yaw, sSp);
  body(narr, t, nSp); body(strg, t, sSp);
  handsFor(narr, t, nSp, HANDS_N, ['Right']);          // his left hand holds the mic
  handsFor(strg, t, sSp, def.hands, ['Left', 'Right']);
  setCamera(t, X0);
  const nodN = {pitch: 0.05 * Math.sin(t * 1.3) + 0.04 * nSp * Math.sin(t * 5.1), yaw: 0.03 * Math.sin(t * 0.8), roll: 0};
  const nod = {pitch: 0.04 * Math.sin(t * 1.1) + 0.06 * sSp * Math.sin(t * 4.3), yaw: 0.03 * Math.sin(t * 0.9), roll: 0.02 * Math.sin(t * 1.7)};
  for (const [a, b, pi, ya, ro] of def.fx) { const w = bump(t, a, b); nod.pitch += pi * w; nod.yaw += ya * w; nod.roll += ro * w; }
  for (const [a, b, amt] of def.shake) { const w = bump(t, a, b); nod.yaw += amt * w * Math.sin(t * 7.5); }
  // narrator nods while he listens
  if (nSp < 0.1) nodN.pitch += 0.05 * Math.max(0, Math.sin(t * 2.2)) ;
  const camP = camera.position;
  const hN = wp(narr.bones.Head), hS = wp(strg.bones.Head);
  headLook(narr, camP.clone().lerp(hS, kf(GAZE_N, t)), t, nodN);
  headLook(strg, camP.clone().lerp(hN, kf(def.gaze, t)), t, nod);
  narr.root.updateMatrixWorld(true); strg.root.updateMatrixWorld(true);
  micFrame(t, strg);
  const nSpeak = speakAmt(t, NARR_SPEAK, 0.08), sSpeak = speakAmt(t, def.speak, 0.08);
  applyFace(narr, t, nSpeak, sSpeak, moodAt(NARR_MOOD, t));
  applyFace(strg, t, sSpeak, nSpeak, moodAt(def.mood, t));
  sun.target.position.set(X0, 0, 6); sun.position.set(X0 + 6, 22, 16);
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
    a.href = URL.createObjectURL(blob); a.download = 'ai_street_interview_v3.' + (recorder.mimeType.includes('mp4') ? 'mp4' : 'webm'); a.click(); recorder = null; $('rc').textContent = '\u23FA Record video';
  };
  recorder.start(); $('rc').textContent = '\u23F9 Recording…'; seek(0); play();
}
function stopRec() { if (recorder && recorder.state !== 'inactive') recorder.stop(); }

(async function () {
  try {
    const lip = JSON.parse($('lip').textContent);
    const bin = atob(lip.b64); const d = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) d[i] = bin.charCodeAt(i);
    LIP = {fps: lip.fps, n: lip.n, d};
    actx = new (window.AudioContext || window.webkitAudioContext)();
    adest = actx.createMediaStreamDestination();
    abuf = await actx.decodeAudioData(embedded('voice'));
    window.__actx = actx;
  } catch (e) { $('ld').textContent = 'Error: ' + e.message; console.error(e); return; }
  const status = () => {
    const have = Object.keys(FILES), missReq = REQUIRED.filter(k => !FILES[k]), missOpt = Object.keys(PREFIX).filter(k => !FILES[k] && !REQUIRED.includes(k));
    $('st').innerHTML = 'Imported ' + have.length + ' of ' + Object.keys(PREFIX).length + ' models.<br>' +
      (missReq.length ? '<b>Still needed:</b> ' + missReq.map(k => PREFIX[k]).join(', ') + '<br>' : '<b>All people are in.</b><br>') +
      (missOpt.length ? '<small>Optional (street, trees, mic): ' + missOpt.map(k => PREFIX[k]).join(' ') + '</small>' : '');
    $('go').disabled = missReq.length > 0;
  };
  const add = files => {
    for (const f of files) { if (!/\.glb$/i.test(f.name)) continue; const k = Object.keys(PREFIX).find(k => f.name.startsWith(PREFIX[k])); if (k) FILES[k] = f; }
    status();
  };
  $('pick').onclick = () => $('file').click(); $('file').onchange = e => add(e.target.files);
  $('pickdir').onclick = () => $('dir').click(); $('dir').onchange = e => add(e.target.files);
  addEventListener('dragover', e => e.preventDefault()); addEventListener('drop', e => { e.preventDefault(); add(e.dataTransfer.files); });
  status();
  $('go').onclick = async () => {
    try {
      $('imp').style.display = 'none'; $('ld').style.display = 'block';
      $('ld').textContent = 'Building the street…'; await buildStreet();
      $('ld').textContent = 'Loading the narrator…';
      narr = await makeChar('narrator', 11); narr.mouthLocal = findMouthLocal(narr);
      for (const [i, n] of NPCS.entries()) {
        $('ld').textContent = 'Loading people ' + (i + 1) + '/' + NPCS.length + '…';
        const c = await makeChar(n.id, n.seed); c.mouthLocal = findMouthLocal(c); c.root.visible = false; npcs.push(c);
      }
      mic = await makeMic(); scene.add(mic);
      $('ld').style.display = 'none';
      render(0); updateUI();
      $('pp').onclick = () => playing ? pause() : play();
      $('sl').oninput = e => seek(+e.target.value / 10000 * DUR);
      $('rc').onclick = () => recorder ? stopRec() : startRec();
      cv.onclick = () => $('pp').onclick();
      window.__dbg = {at: t => { render(t); return t; }, ready: true};
      window.__ready = true; loop();
    } catch (e) { $('ld').style.display = 'block'; $('ld').textContent = 'Error: ' + e.message; console.error(e); window.__err = String(e && e.stack || e); }
  };
  window.__lite = {add, FILES};
})();
