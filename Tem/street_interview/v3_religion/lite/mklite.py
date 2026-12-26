s=open('src/main.js').read()
def rep(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(s.count(a),a[:70])
    s=s.replace(a,b)
def cut(a,b,new):
    global s
    i=s.index(a); j=s.index(b,i); s=s[:i]+new+s[j:]

# ---- A. loader: models come from files the user imports (no embedded models) ----
cut("/* ---------- asset loading","/* ---------- renderer / scene ---------- */",'''/* ---------- asset loading: you import the original .glb files yourself (nothing is embedded or compressed) ---------- */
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

''')

# ---- B. street: every scenery model is optional ----
rep("  const road = await loadGLB('road');\n  for (let i = -7; i <= 7; i++) {","  const road = await loadGLB('road');\n  if (!road) { const rd = new THREE.Mesh(new THREE.PlaneGeometry(900, 9), new THREE.MeshStandardMaterial({color: 0x3b3d42, roughness: 1})); rd.rotation.x = -Math.PI / 2; rd.position.y = 0.01; rd.receiveShadow = true; scene.add(rd); }\n  else for (let i = -7; i <= 7; i++) {")
rep("const gls = {}; for (const n of new Set([...names, 'petrol'])) gls[n] = await loadGLB(n);","const gls = {}; for (const n of new Set([...names, 'petrol'])) { const g0 = await loadGLB(n); if (g0) gls[n] = g0; }\n  const haveB = Object.keys(gls).filter(n => n !== 'petrol');")
rep("  for (const side of [-1, 1]) {\n    const R = rng(side > 0 ? 7 : 19);","  if (haveB.length) for (const side of [-1, 1]) {\n    const R = rng(side > 0 ? 7 : 19);")
rep("      let nm = names[k++ % names.length];\n      if (side < 0 && x > -42 && x < -12 && !gls.__p) { nm = 'petrol'; gls.__p = 1; }","      let nm = names[k++ % names.length];\n      if (!gls[nm]) nm = haveB[k % haveB.length];\n      if (side < 0 && x > -42 && x < -12 && !gls.__p && gls.petrol) { nm = 'petrol'; gls.__p = 1; }")
rep("  for (let x = -140; x <= 140; x += 14) {\n    const l = inst(lamp2);","  if (lamp && lamp2) for (let x = -140; x <= 140; x += 14) {\n    const l = inst(lamp2);")
rep("  const putOak = (x, z, h, rot) => {\n    const o = inst(nearAny(x) ? oak : oakLod);","  const putOak = (x, z, h, rot) => {\n    const pick = nearAny(x) ? (oak || oakLod) : (oakLod || oak); if (!pick) return;\n    const o = inst(pick);")
rep("  const s = normalized(inst(stall)); s.position.set(7.5, SIDEWALK_Y, -5.55); shadowify(s); scene.add(s);","  if (stall) { const s = normalized(inst(stall)); s.position.set(7.5, SIDEWALK_Y, -5.55); shadowify(s); scene.add(s); }")
rep("    const gl = await loadGLB(id);\n    const o = inst(gl); const g = new THREE.Group();","    const gl = await loadGLB(id); if (!gl) continue;\n    const o = inst(gl); const g = new THREE.Group();")

# ---- C. characters remember their rest pose ----
rep("  scene.add(root);\n  return {root, face, bones, mixer, acts, seed, rnd: rng(seed), id};","  const rest = {}; for (const [n, b] of Object.entries(bones)) rest[n] = b.quaternion.clone();\n  scene.add(root);\n  return {root, face, bones, mixer, acts, seed, rnd: rng(seed), id, rest};")

# ---- mic: real GLB if imported, otherwise a plain stand-in ----
cut("async function makeMic() {","/* ---------- mouth position","""async function makeMic() {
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

""")
open('src/lite_stage1.js','w').write(s)
print('ok')

# ================= stage 2 =================
s=open('src/lite_stage1.js').read()

# ---- D. head: rebuilt from the rest pose every frame (never layered on the clip's own head motion) ----
cut("function headLook(ch, tgt, t, nod) {","/* ---------- camera:",'''function headLook(ch, tgt, t, nod) {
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
  const lift = {Left: 0, Right: 0};
  for (const side of sides) {
    const s = side === 'Left' ? 1 : -1, ph = ch.seed + (s > 0 ? 0 : 2.1);
    const P = handParams(hands[side[0]], s, t, amp, ph, hy / k);
    setHand(ch, side, P, k);
    lift[side] = P.sh;
  }
}
const HANDS_N = {R: [[0, 'pocket'], [0.1, 'beat'], [1.4, 'pocket'], [3.35, 'beat'], [4.9, 'flick'], [6.4, 'pocket']]};
NPCS[0].hands = {L: [[0, 'pocket'], [1.7, 'beat'], [3.05, 'pocket'], [6.9, 'shrug'], [8.5, 'beat'], [10.3, 'pocket']], R: [[0, 'pocket']]};
NPCS[1].hands = {L: [[10.4, 'pocket'], [10.7, 'beat'], [12.5, 'flick'], [13.7, 'pocket']], R: [[10.4, 'pocket']]};
NPCS[2].hands = {L: [[13.9, 'pocket'], [15.3, 'shrug'], [16.5, 'pocket']], R: [[13.9, 'chin'], [15.4, 'pocket']]};
NPCS[3].hands = {L: [[16.6, 'pocket'], [17.0, 'beat'], [19.8, 'wide'], [21.6, 'pocket']], R: [[16.6, 'pocket']]};
NPCS[4].hands = {L: [[22.0, 'chin'], [22.45, 'shrug'], [23.15, 'pocket']], R: [[22.0, 'pocket']]};

''')

# fix chin hand side + shoulder shrug
rep("NPCS[2].hands = {L: [[13.9, 'pocket'], [15.3, 'shrug'], [16.5, 'pocket']], R: [[13.9, 'chin'], [15.4, 'pocket']]};","NPCS[2].hands = {L: [[13.9, 'chin'], [15.3, 'shrug'], [16.5, 'pocket']], R: [[13.9, 'pocket']]};")
rep('''  const lift = {Left: 0, Right: 0};
  for (const side of sides) {
    const s = side === 'Left' ? 1 : -1, ph = ch.seed + (s > 0 ? 0 : 2.1);
    const P = handParams(hands[side[0]], s, t, amp, ph, hy / k);
    setHand(ch, side, P, k);
    lift[side] = P.sh;
  }''','''  const Ps = {};
  for (const side of sides) {
    const s = side === 'Left' ? 1 : -1, ph = ch.seed + (s > 0 ? 0 : 2.1);
    Ps[side] = handParams(hands[side[0]], s, t, amp, ph, hy / k);
    const sh = ch.bones[side + 'Shoulder'];
    if (sh && Ps[side].sh) { rotateBoneWorld(sh, new THREE.Quaternion().setFromAxisAngle(V3(Math.sin(ch.root.rotation.y), 0, Math.cos(ch.root.rotation.y)), s * Ps[side].sh)); sh.updateMatrixWorld(true); }
  }
  for (const side of sides) setHand(ch, side, Ps[side], k);''')

# ---- F. camera: always BOTH people in frame ----
cut("const shots = [","function setCamera",'''const FOV = 54, LY = 1.25;
// every shot is a two-shot: both people, head to knees, at all times. Only angle, height and slow push change.
const two = (x0, x1, y, d0, d1) => (t, p) => ({pos: [lerp(x0, x1, p), y, KZ + lerp(d0, d1, sstep(p))], look: [0.0, LY, KZ], fov: FOV});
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
''')
rep("  poseChar(narr, t, X0 + XN, YN, nSp);\n  poseChar(strg, t, X0 + def.dx, def.yaw, sSp);\n  setCamera(t, X0);","  poseChar(narr, t, X0 + XN, YN, nSp);\n  poseChar(strg, t, X0 + def.dx, def.yaw, sSp);\n  body(narr, t, nSp); body(strg, t, sSp);\n  handsFor(narr, t, nSp, HANDS_N, ['Right']);          // his left hand holds the mic\n  handsFor(strg, t, sSp, def.hands, ['Left', 'Right']);\n  setCamera(t, X0);")

# ---- H. boot: import the models yourself ----
cut("/* ---------- boot ---------- */","\0END" if False else s[-1:] if False else "(async function () {",'')
i=s.index("(async function () {"); s=s[:i]+'''(async function () {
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
    $('ld').innerHTML = 'Imported ' + have.length + ' of ' + Object.keys(PREFIX).length + ' models.<br>' +
      (missReq.length ? '<b>Still needed:</b> ' + missReq.map(k => PREFIX[k]).join(', ') + '<br>' : '<b>All people are in.</b><br>') +
      (missOpt.length ? '<small>Optional (street, trees, mic): ' + missOpt.map(k => PREFIX[k]).join(' ') + '</small>' : '');
    $('go').disabled = missReq.length > 0;
  };
  const add = files => {
    for (const f of files) { if (!/\\.glb$/i.test(f.name)) continue; const k = Object.keys(PREFIX).find(k => f.name.startsWith(PREFIX[k])); if (k) FILES[k] = f; }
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
'''
# TUNE sign switches for quick testing from the console
s=s.replace("const ARKIT = {};","const ARKIT = {};") 
open('src/lite.js','w').write(s)
print(len(s))
