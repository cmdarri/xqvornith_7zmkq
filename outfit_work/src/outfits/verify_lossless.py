"""Compare the built GLB against the untouched original: face meshes + blendshapes, images, existing animation tracks."""
import sys, numpy as np
import os as _os
_D = _os.path.dirname(_os.path.abspath(__file__)); _REPO = _os.path.abspath(_D + '/../../..')
sys.path[:0] = [_D, _os.path.dirname(_D)]
from gltfkit import GLB
a = GLB(_REPO + '/models/couple_studio.glb'); b = GLB(sys.argv[1])
def view(g, i):
    v = g.j['bufferViews'][i]; o = v.get('byteOffset', 0); return bytes(g.bin[o:o + v['byteLength']])
def acc(g, i):
    x = g.j['accessors'][i]; out = [(x['componentType'], x['count'], x['type'])]
    if 'bufferView' in x: out.append(view(g, x['bufferView']))
    if 'sparse' in x: out += [x['sparse']['count'], view(g, x['sparse']['indices']['bufferView']), view(g, x['sparse']['values']['bufferView'])]
    return out
bad = 0; shapes = 0
for node in (257, 258, 329, 330):
    ma = a.j['meshes'][a.nodes[node]['mesh']]; mb = b.j['meshes'][b.nodes[node]['mesh']]
    for pa, pb in zip(ma['primitives'], mb['primitives']):
        for k, v in pa['attributes'].items(): bad += acc(a, v) != acc(b, pb['attributes'][k])
        for ta, tb in zip(pa.get('targets', []), pb.get('targets', [])):
            shapes += 1
            for k, v in ta.items(): bad += acc(a, v) != acc(b, tb[k])
print('face/hair meshes + blendshape data: %d differences (%d targets compared)' % (bad, shapes))
ib = 0
for x, y in zip(a.j['images'], b.j['images']): ib += view(a, x['bufferView']) != view(b, y['bufferView'])
print('original textures: %d of %d changed' % (ib, len(a.j['images'])))
n = d = 0
for x, y in zip(a.j['animations'], b.j['animations']):
    ych = {(c['target']['node'], c['target']['path']): c for c in y['channels']}
    for c in x['channels']:
        if 'Cloth_Coat' in a.nodes[c['target']['node']].get('name', ''): continue
        k = (c['target']['node'], c['target']['path']); n += 1
        sa = x['samplers'][c['sampler']]
        if k not in ych: d += 1; continue
        sb = y['samplers'][ych[k]['sampler']]
        d += acc(a, sa['input']) != acc(b, sb['input']) or acc(a, sa['output']) != acc(b, sb['output'])
print('existing animation tracks: %d of %d changed' % (d, n))
