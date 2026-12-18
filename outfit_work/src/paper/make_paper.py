"""Add the Narator-studio paper (+ its hold animation) to the old man (husband) of couple_studio_outfits.glb.
Writes models/couple_studio_outfits_paper.glb. Original files are not touched.
Rig is identical (179 bones, same node indices), so Narator clips' left-arm/hand tracks drop straight in."""
import sys, os, copy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from gltfkit import *
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(REPO, 'models', 'Narator studio 2026-12-17 04-23 PM v2.glb')
BASE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'models', 'couple_studio_outfits.glb')
DST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'models', 'couple_studio_outfits_paper.glb')
S = GLB(SRC); D = GLB(BASE); W = Writer(D); j = W.j

def nid(g, name):
    r = [i for i, n in enumerate(g.nodes) if n.get('name') == name]; assert len(r) == 1, (name, r); return r[0]
assert nid(S, 'LeftHand') == nid(D, 'LeftHand')   # identical rig indices
hand = nid(D, 'LeftHand'); paper_s = nid(S, 'Paper')

# ---- copy accessors (raw bytes) from SRC into W, cached
acc_map = {}
def cp_acc(i):
    if i in acc_map: return acc_map[i]
    a = copy.deepcopy(S.j['accessors'][i]); bv = S.j['bufferViews'][a['bufferView']]
    assert not bv.get('byteStride') or bv['byteStride'] == np.dtype(COMP[a['componentType']]).itemsize * NCOMP[a['type']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    size = np.dtype(COMP[a['componentType']]).itemsize * NCOMP[a['type']] * a['count']
    a['bufferView'] = W.add_bufferview(bytes(S.bin[o:o + size]), bv.get('target')); a.pop('byteOffset', None)
    j['accessors'].append(a); acc_map[i] = len(j['accessors']) - 1; return acc_map[i]

# ---- paper mesh + materials + texture
mesh = copy.deepcopy(S.j['meshes'][S.nodes[paper_s]['mesh']])
tex_map = {}; img_map = {}
def cp_tex(ti):
    if ti in tex_map: return tex_map[ti]
    t = copy.deepcopy(S.j['textures'][ti]); si = t['source']
    if si not in img_map:
        im = copy.deepcopy(S.j['images'][si]); bv = S.j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
        im['bufferView'] = W.add_bufferview(bytes(S.bin[o:o + bv['byteLength']])); j['images'].append(im); img_map[si] = len(j['images']) - 1
    t['source'] = img_map[si]
    if 'sampler' in t:
        j.setdefault('samplers', []).append(copy.deepcopy(S.j['samplers'][t['sampler']])); t['sampler'] = len(j['samplers']) - 1
    j['textures'].append(t); tex_map[ti] = len(j['textures']) - 1; return tex_map[ti]
for p in mesh['primitives']:
    m = copy.deepcopy(S.j['materials'][p['material']])
    assert 'extensions' not in m, m
    bct = m['pbrMetallicRoughness']['baseColorTexture']; bct['index'] = cp_tex(bct['index'])
    j['materials'].append(m); p['material'] = len(j['materials']) - 1
    p['attributes'] = {k: cp_acc(v) for k, v in p['attributes'].items()}
    p['indices'] = cp_acc(p['indices'])
    p['targets'] = [{k: cp_acc(v) for k, v in t.items()} for t in p['targets']]
j['meshes'].append(mesh)
pn = copy.deepcopy(S.nodes[paper_s]); pn['mesh'] = len(j['meshes']) - 1; pn.pop('children', None)
j['nodes'].append(pn); paper_d = len(j['nodes']) - 1
j['nodes'][hand].setdefault('children', []).append(paper_d)

# ---- animations
def clip(g, name): return [a for a in g.j['animations'] if a['name'] == name][0]
def tracks(a): return {(c['target']['node'], c['target']['path']): a['samplers'][c['sampler']] for c in a['channels']}
def vals(g, s): return g.acc(s['output'])
def changed_nodes(paper_name, plain_name):
    P = tracks(clip(S, paper_name)); B = tracks(clip(S, plain_name)); out = set()
    for k, s in P.items():
        if k[0] == paper_s: continue
        if k not in B: out.add(k[0]); continue
        a, b = vals(S, s), vals(S, B[k])
        if a.shape != b.shape or np.abs(a - b).max() > 1e-4: out.add(k[0])
    return out

def make(new, couple, paper_clip, plain_clip):
    src = clip(S, paper_clip); P = tracks(src)
    ch = changed_nodes(paper_clip, plain_clip)
    dst = copy.deepcopy(clip(D, couple)); dst['name'] = new
    have = {(c['target']['node'], c['target']['path']): k for k, c in enumerate(dst['channels'])}
    n_rep = n_add = 0
    for (node, path), s in P.items():
        if node != paper_s and node not in ch: continue
        tnode = paper_d if node == paper_s else node
        smp = {'input': cp_acc(s['input']), 'output': cp_acc(s['output']), 'interpolation': s.get('interpolation', 'LINEAR')}
        dst['samplers'].append(smp); si = len(dst['samplers']) - 1
        key = (tnode, path)
        if key in have: dst['channels'][have[key]]['sampler'] = si; n_rep += 1
        else: dst['channels'].append({'sampler': si, 'target': {'node': tnode, 'path': path}}); n_add += 1
    j['animations'].append(dst)
    print(f'{new:22s} <- {couple} + {paper_clip}: {len(ch)} bones, {n_rep} channels replaced, {n_add} added')

make('Both_Idle_Paper',     'Both_Idle',      'SitIdle_Paper', 'SitIdle')
make('Husband_Talks_Paper', 'Husband_Talks',  'SitIdle_Paper', 'SitIdle')
make('Wife_Talks_Paper',    'Wife_Talks',     'SitIdle_Paper', 'SitIdle')
make('Both_Talk_Paper',     'Both_Talk',      'SitTalk_Paper', 'SitTalk')
make('Both_Read_Paper',     'Both_Idle',      'SitRead_Paper', 'SitIdle')
W.save(DST)
print(DST, '%.1f MB' % (os.path.getsize(DST) / 1e6), 'paper node', paper_d, 'under node', hand)
