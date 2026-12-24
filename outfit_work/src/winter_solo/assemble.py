"""python3 assemble.py OUT.glb look [look ...] [--keep-overcoat]   -> classic + the looks + glasses, with spring-bone physics baked."""
import sys, os, copy, argparse
from wear import *
from gltfkit import Writer, Anim, world_matrices, mat2quat, quat2mat
from narrator_add_suit import sweep as glb_sweep

FPS = 30
LOOPS = {'SitIdle', 'SitTalk', 'SitWave', 'StandIdle', 'SitIdle_Paper', 'SitTalk_Paper', 'SitRead_Paper'}
SK = G.j['skins'][0]
JN = [G.j['nodes'][i]['name'] for i in SK['joints']]
IBM = G.acc(SK['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
CHAR = [a['name'] for a in G.j['animations'] if any(c['target']['node'] == NODE['Hips'] for c in a['channels'])]
ANIMS = {a['name']: Anim(G, i) for i, a in enumerate(G.j['animations']) if a['name'] in CHAR}
_PC = {}

def parent_mats(clip, parent):
    k = (clip, parent)
    if k not in _PC:
        a = ANIMS[clip]; dur = float(a.duration); n = int(round(dur * FPS))
        ts = np.linspace(0, dur, n + 1); node = NODE[parent]; ibm = IBM[JN.index(parent)]
        _PC[k] = (ts, np.array([world_matrices(G, a, t, [node])[node] @ ibm for t in ts]))
    return _PC[k]

def qarc(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); d = float(a @ b)
    q = np.r_[np.cross(a, b), 1 + d]; return q / np.linalg.norm(q)

def simulate(c, clip):
    ts, D = parent_mats(clip, c['parent']); P0 = c['pts']; n = len(P0) - 1
    L = np.linalg.norm(np.diff(P0, axis=0), axis=1)
    seq = list(range(len(ts)))
    if clip in LOOPS: run = seq[:-1] * 2 + seq; warm = 0
    else: run = [0] * 90 + seq
    Dr = D[run]
    tgt0 = (D[run[0]][:3, :3] @ P0.T).T + D[run[0]][:3, 3]
    p = tgt0.copy(); prev = p.copy(); frames = []
    sub = 4; prevD = Dr[0]
    for Di in Dr:
        for s_ in range(sub):
            f = (s_ + 1) / sub; Df = prevD * (1 - f) + Di * f
            R = Df[:3, :3]; T_ = (R @ P0.T).T + Df[:3, 3]
            new = p + (p - prev) * (1 - c['damp'])
            prev = p.copy(); new[0] = T_[0]
            for i in range(1, n + 1):
                rest = R @ (P0[i] - P0[i - 1])
                d = rest * (1 - c['grav']) + np.array([0, -L[i - 1], 0]) * c['grav']
                if c['grav'] == 0: d = rest
                d *= L[i - 1] / np.linalg.norm(d)
                new[i] += c['stiff'] * (new[i - 1] + d - new[i])
                if c['front'] is not None:
                    nw = R @ np.array(c['front'], float)
                    depth = (new[i] - T_[i]) @ nw
                    if depth < -0.001:
                        new[i] += nw * (-0.001 - depth); prev[i] += nw * ((new[i] - prev[i]) @ nw)   # no bounce off the coat
                v = new[i] - new[i - 1]; new[i] = new[i - 1] + v * (L[i - 1] / np.linalg.norm(v))
            p = new
        prevD = Di; frames.append(p.copy())
    frames = np.array(frames)[-len(ts):]; Dm = D
    q = np.zeros((len(ts), n, 4))
    for k in range(len(ts)):
        R = Dm[k][:3, :3].copy()
        for i in range(n):
            dl = R.T @ (frames[k, i + 1] - frames[k, i])
            q[k, i] = qarc(P0[i + 1] - P0[i], dl); R = R @ quat2mat(q[k, i])
    if clip in LOOPS:   # close the loop
        m = max(4, len(ts) // 5)
        for j in range(m):
            w = smoothstep((j + 1) / m); k = len(ts) - m + j
            for i in range(n):
                a, b = q[k, i], q[0, i]
                if a @ b < 0: b = -b
                x = a * (1 - w) + b * w; q[k, i] = x / np.linalg.norm(x)
    for k in range(1, len(ts)):
        for i in range(n):
            if q[k, i] @ q[k - 1, i] < 0: q[k, i] *= -1
    ends = q[[0, -1]].copy()
    q = gaussian_filter1d(q, 2.0, axis=0, mode='wrap' if clip in LOOPS else 'nearest')     # take out frame-to-frame jitter
    if clip not in LOOPS: q[[0, -1]] = ends
    q /= np.linalg.norm(q, axis=2, keepdims=True)
    return ts, q

class Out:
    def __init__(s):
        s.wr = Writer(G); s.j = s.wr.j; s.imgs = {}; s.mats = {}
        s.j['samplers'].append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}); s.smp = len(s.j['samplers']) - 1
    def tex(s, f):
        if f not in s.imgs:
            im = s.wr.add_image(open(f'{TEXD}/{f}.jpg', 'rb').read(), 'image/jpeg'); s.j['images'][im]['name'] = f
            s.j['textures'].append({'source': im, 'sampler': s.smp}); s.imgs[f] = len(s.j['textures']) - 1
        return s.imgs[f]
    def material(s, m):
        if m['name'] not in s.mats:
            col = list(m['color'] or (1, 1, 1)) + [m['alpha'] if m['alpha'] is not None else 1.0]
            pbr = {'baseColorFactor': col, 'roughnessFactor': m['rough'], 'metallicFactor': m['metal']}
            d = {'name': m['name'], 'pbrMetallicRoughness': pbr, 'doubleSided': m['double']}
            if m['tex']:
                t = m['tex']
                pbr['baseColorTexture'] = {'index': s.tex(t if t == 'tortoise' and False else t + '_c')}
                if os.path.exists(f'{TEXD}/{t}_n.jpg'): d['normalTexture'] = {'index': s.tex(t + '_n'), 'scale': m['nscale']}
            if m['alpha'] is not None: d['alphaMode'] = 'BLEND'
            s.j['materials'].append(d); s.mats[m['name']] = len(s.j['materials']) - 1
        return s.mats[m['name']]
    def mesh(s, name, V, T, mat, UV, J, W, N=None, seated=None):
        wr = s.wr; V = np.asarray(V, float)
        N = N if N is not None else normals(V, np.asarray(T))
        at = {'POSITION': wr.add_accessor(V, 'VEC3', 5126, 34962, minmax=True), 'NORMAL': wr.add_accessor(N, 'VEC3', 5126, 34962),
              'TEXCOORD_0': wr.add_accessor(UV if UV is not None else np.zeros((len(V), 2)), 'VEC2', 5126, 34962),
              'JOINTS_0': wr.add_accessor(J, 'VEC4', 5123, 34962), 'WEIGHTS_0': wr.add_accessor(W / W.sum(1, keepdims=True), 'VEC4', 5126, 34962)}
        T = np.asarray(T)
        pr = {'attributes': at, 'indices': wr.add_accessor(T.reshape(-1, 1), 'SCALAR', 5123 if len(V) < 65535 else 5125, 34963), 'material': s.material(mat)}
        me = {'name': name, 'primitives': [pr]}
        if seated is not None:
            pr['targets'] = [{'POSITION': wr.add_accessor(seated[0], 'VEC3', 5126, 34962, minmax=True), 'NORMAL': wr.add_accessor(seated[1], 'VEC3', 5126, 34962)}]
            me['weights'] = [0.0]; me['extras'] = {'targetNames': ['seated']}
        s.j['meshes'].append(me); return len(s.j['meshes']) - 1
    def node(s, name, parent, **kw):
        s.j['nodes'].append(dict(name=name, **kw)); i = len(s.j['nodes']) - 1
        s.j['nodes'][parent].setdefault('children', []).append(i); return i

def install_chains(o, chains):
    """new joints appended to the skin; returns per chain the list of skin joint ids"""
    sk = o.j['skins'][0]; ibms = [G.acc(SK['inverseBindMatrices']).reshape(-1, 16)]; ids = []
    for c in chains:
        pj = JN.index(c['parent']); ppos = np.linalg.inv(IBM[pj])[:3, 3]
        assert np.allclose(IBM[pj][:3, :3], np.eye(3), atol=1e-4)
        parent = NODE[c['parent']]; cj = []; nodes = []
        for k in range(len(c['pts']) - 1):
            nd = o.node(f'Cloth_{c["name"]}_{k}', parent, translation=[float(x) for x in c['pts'][k] - ppos])
            M_ = np.eye(4); M_[:3, 3] = -c['pts'][k]; ibms.append(M_.T.reshape(1, 16))
            sk['joints'].append(nd); cj.append(len(sk['joints']) - 1); nodes.append(nd); parent = nd; ppos = c['pts'][k]
        ids.append(cj); c['nodes'] = nodes
    sk['inverseBindMatrices'] = o.wr.add_accessor(np.concatenate(ibms), 'MAT4', 5126)
    for a in o.j['animations']:
        if a['name'] not in CHAR: continue
        tin = None
        for c in chains:
            ts, q = simulate(c, a['name'])
            if tin is None: tin = o.wr.add_accessor(ts.astype(np.float32), 'SCALAR', 5126, minmax=True)
            for k, nd in enumerate(c['nodes']):
                a['samplers'].append({'input': tin, 'output': o.wr.add_accessor(q[:, k], 'VEC4', 5126), 'interpolation': 'LINEAR'})
                a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': nd, 'path': 'rotation'}})
    return ids

def chain_weights(J, W, s_, ids, parent_id, rigid_all):
    n = len(ids); m = len(s_)
    J = np.zeros((m, 4), np.int64); W = np.zeros((m, 4))
    if rigid_all: J[:, 0] = ids[0]; W[:, 0] = 1; return J, W
    x = np.clip(s_ - 0.5, 0, n - 1); k0 = np.floor(x).astype(int); k1 = np.minimum(k0 + 1, n - 1); f = smoothstep(x - k0)
    ids = np.array(ids)
    J[:, 0] = ids[k0]; J[:, 1] = ids[k1]; W[:, 0] = 1 - f; W[:, 1] = f
    return J, W

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('looks', nargs='+'); ap.add_argument('--keep-overcoat', action='store_true')
    a = ap.parse_args()
    o = Out(); j = o.j; narrator = NODE['Narrator']
    built = [(k, LOOKS[k][0]()) for k in a.looks]
    chains = [c for _, w in built for c in w.chains]
    ids = install_chains(o, chains); base = 0
    morph_nodes = []; options = j['scenes'][0]['extras']['outfits']['husband']['options']
    for key, w in built:
        gname = 'Outfit_Husband_' + key.capitalize()
        grp = o.node(gname, narrator, children=[], extras={'outfit_character': 'husband', 'outfit_id': key})
        for p in w.out:
            J, W = p['J'], p['W']
            if p['chain']:
                ci, s_, rigid = p['chain']; J, W = chain_weights(J, W, s_, ids[base + ci], None, rigid)
            me = o.mesh(p['name'], p['V'], p['T'], p['mat'], p['UV'], J, W, p['N'], p['seated'])
            nd = o.node(p['name'], grp, mesh=me, skin=0)
            if p['seated'] is not None: morph_nodes.append(nd)
        if key == 'knit':   # bare hands: the classic hand mesh, shared
            o.node('Knit_Hands', grp, mesh=j['nodes'][NODE['Classic_husband_skin']]['mesh'], skin=0)
        base += len(w.chains)
        options.append({'id': key, 'label': LOOKS[key][1], 'node': gname})
    # glasses: rigid on the head, independent of the outfit
    acc = o.node('Accessory_Glasses', narrator, children=[], extras={'accessory_id': 'glasses', 'accessory_character': 'husband'})
    hid = JN.index('Head')
    for p in glasses():
        J = np.zeros((len(p['V']), 4), np.int64); W = np.zeros((len(p['V']), 4)); J[:, 0] = hid; W[:, 0] = 1
        o.node(p['name'], acc, mesh=o.mesh(p['name'], p['V'], p['T'], p['mat'], p['UV'], J, W), skin=0)
    j['scenes'][0]['extras']['accessories'] = [{'id': 'glasses', 'label': 'Tortoiseshell glasses', 'node': 'Accessory_Glasses', 'default': True}]
    # seated-drape weight follows the existing overcoat's curve in every clip
    t = NODE['Overcoat_Shell']
    for an in j['animations']:
        src = [c for c in an['channels'] if c['target']['node'] == t and c['target']['path'] == 'weights']
        if not src: continue
        for n in morph_nodes:
            an['samplers'].append(copy.deepcopy(an['samplers'][src[0]['sampler']]))
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': n, 'path': 'weights'}})
    if not a.keep_overcoat:
        r = NODE['Outfit_Husband_Overcoat']; j['nodes'][narrator]['children'].remove(r)
        j['scenes'][0]['extras']['outfits']['husband']['options'] = [x for x in options if x['id'] != 'overcoat']
    glb_sweep(o.wr); o.wr.save(a.out)
    print(a.out, round(os.path.getsize(a.out) / 1048576, 2), 'MB', 'joints', len(o.wr.j['skins'][0]['joints']), 'chains', len(chains))

if __name__ == '__main__':
    main()
