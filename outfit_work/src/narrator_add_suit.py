"""Copy a husband outfit from a couple studio GLB into a solo Narator studio GLB, losslessly (nothing is recompressed or resized).

    python3 narrator_add_suit.py SOLO.glb COUPLE.glb OUT.glb --add overcoat [--drop parka]

--add   outfit id(s) to copy from the couple file (husband only, the solo file has one character)
--drop  outfit id(s) to remove from the solo file (use it to make one file per suit; 'classic' always stays)

Both files share the same 179-joint 'Narrator' skeleton (checked here, with its inverse bind matrices), so the garments
skin straight onto the solo skeleton. The 'seated' drape morph of each new garment is driven by the same weight curves
the solo clips already use for the parka (ramp on StandUp / SitDown, 1 when seated, 0 when standing).
Unused data (nodes, meshes, materials, textures, accessors) left behind by --drop is swept out, bytes of the rest are untouched.
"""
import json, struct, copy, sys, argparse, hashlib
import numpy as np


class G:
    def __init__(s, path):
        b = open(path, 'rb').read(); off = 12; s.bin = None
        while off < len(b):
            cl, ct = struct.unpack('<II', b[off:off + 8]); d = b[off + 8:off + 8 + cl]; off += 8 + cl
            if ct == 0x4E4F534A: s.j = json.loads(d)
            elif ct == 0x004E4942: s.bin = bytearray(d)

    def save(s, path):
        while len(s.bin) % 4: s.bin.append(0)
        s.j['buffers'] = [{'byteLength': len(s.bin)}]
        js = json.dumps(s.j, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(s.bin)))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(s.bin), 0x004E4942)); f.write(bytes(s.bin))

    def node_by_name(s, name):
        r = [i for i, n in enumerate(s.j['nodes']) if n.get('name') == name]
        assert len(r) == 1, (name, r)
        return r[0]

    def parent_of(s, idx):
        for i, n in enumerate(s.j['nodes']):
            if idx in n.get('children', []): return i

    def subtree(s, root):
        out = []; st = [root]
        while st:
            i = st.pop(0); out.append(i); st += s.j['nodes'][i].get('children', [])
        return out

    def acc_bytes(s, i):
        a = s.j['accessors'][i]; bv = s.j['bufferViews'][a['bufferView']]
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        sz = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[a['componentType']]
        return bytes(s.bin[o:o + a['count'] * n * sz])


def check_same_skeleton(S, C):
    ks, kc = S.j['skins'][0], C.j['skins'][0]
    ns = [S.j['nodes'][i]['name'] for i in ks['joints']]; nc = [C.j['nodes'][i]['name'] for i in kc['joints']]
    assert ns == nc, 'joint lists differ'
    a = np.frombuffer(S.acc_bytes(ks['inverseBindMatrices']), np.float32); b = np.frombuffer(C.acc_bytes(kc['inverseBindMatrices']), np.float32)
    assert np.allclose(a, b, atol=1e-6), 'inverse bind matrices differ'


def import_outfit(S, C, outfit_node_name, parent_name):
    """append the whole outfit node subtree (with meshes, morph targets, materials, textures) from C to S"""
    js, jc = S.j, C.j
    order = C.subtree(C.node_by_name(outfit_node_name))
    nmap = {i: len(js['nodes']) + k for k, i in enumerate(order)}
    for i in order:
        n = copy.deepcopy(jc['nodes'][i])
        if 'children' in n: n['children'] = [nmap[c] for c in n['children']]
        js['nodes'].append(n)
    bvm, am, imm, txm, mtm, spm, mm = {}, {}, {}, {}, {}, {}, {}

    def bv(i):
        if i not in bvm:
            b = dict(jc['bufferViews'][i]); o = b.get('byteOffset', 0)
            while len(S.bin) % 4: S.bin.append(0)
            b['byteOffset'] = len(S.bin); S.bin += C.bin[o:o + b['byteLength']]; b['buffer'] = 0
            js['bufferViews'].append(b); bvm[i] = len(js['bufferViews']) - 1
        return bvm[i]

    def acc(i):
        if i not in am:
            a = copy.deepcopy(jc['accessors'][i])
            if 'bufferView' in a: a['bufferView'] = bv(a['bufferView'])
            if 'sparse' in a:
                for k in ('indices', 'values'): a['sparse'][k]['bufferView'] = bv(a['sparse'][k]['bufferView'])
            js['accessors'].append(a); am[i] = len(js['accessors']) - 1
        return am[i]

    def image(i):
        if i not in imm:
            im = dict(jc['images'][i]); im['bufferView'] = bv(im['bufferView'])
            js.setdefault('images', []).append(im); imm[i] = len(js['images']) - 1
        return imm[i]

    def sampler(i):
        if i not in spm:
            js.setdefault('samplers', []).append(copy.deepcopy(jc['samplers'][i])); spm[i] = len(js['samplers']) - 1
        return spm[i]

    def texture(i):
        if i not in txm:
            t = dict(jc['textures'][i]); t['source'] = image(t['source'])
            if 'sampler' in t: t['sampler'] = sampler(t['sampler'])
            js.setdefault('textures', []).append(t); txm[i] = len(js['textures']) - 1
        return txm[i]

    def fix_tex(d):
        for k, v in d.items():
            if isinstance(v, dict):
                if 'Texture' in k and 'index' in v: v['index'] = texture(v['index'])
                else: fix_tex(v)

    def material(i):
        if i not in mtm:
            m = copy.deepcopy(jc['materials'][i]); fix_tex(m)
            js['materials'].append(m); mtm[i] = len(js['materials']) - 1
        return mtm[i]

    def mesh(i):
        if i not in mm:
            m = copy.deepcopy(jc['meshes'][i])
            for p in m['primitives']:
                p['attributes'] = {k: acc(v) for k, v in p['attributes'].items()}
                if 'indices' in p: p['indices'] = acc(p['indices'])
                if 'material' in p: p['material'] = material(p['material'])
                if 'targets' in p: p['targets'] = [{k: acc(v) for k, v in t.items()} for t in p['targets']]
            js['meshes'].append(m); mm[i] = len(js['meshes']) - 1
        return mm[i]

    for i in order:
        n = js['nodes'][nmap[i]]
        if 'mesh' in n: n['mesh'] = mesh(n['mesh'])
    P = js['nodes'][S.node_by_name(parent_name)]
    P['children'].append(nmap[order[0]])
    return [nmap[i] for i in order]


def drive_seated_like(S, template_node_name, new_nodes):
    """give every morphing new node the same 'seated' weight curve as an existing garment, in every clip that has one"""
    j = S.j; t = S.node_by_name(template_node_name)
    morph = [n for n in new_nodes if 'mesh' in j['nodes'][n] and j['meshes'][j['nodes'][n]['mesh']].get('weights')]
    done = 0
    for a in j['animations']:
        src = [c for c in a['channels'] if c['target']['node'] == t and c['target']['path'] == 'weights']
        if not src: continue
        for n in morph:
            a['samplers'].append(copy.deepcopy(a['samplers'][src[0]['sampler']]))
            a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': n, 'path': 'weights'}})
        done += 1
    return len(morph), done


def sweep(S):
    """drop everything not reachable from the scenes, renumber, repack the binary (bytes of kept data unchanged)"""
    j = S.j; N = j['nodes']; seen = set(); st = [r for sc in j['scenes'] for r in sc['nodes']]
    for sk in j['skins']:
        st += sk['joints']
        if 'skeleton' in sk: st.append(sk['skeleton'])
    while st:
        i = st.pop()
        if i in seen: continue
        seen.add(i); st += N[i].get('children', [])
    keep = sorted(seen); nm = {o: k for k, o in enumerate(keep)}
    j['nodes'] = [N[i] for i in keep]
    for n in j['nodes']:
        if 'children' in n: n['children'] = [nm[c] for c in n['children']]
    for sc in j['scenes']: sc['nodes'] = [nm[r] for r in sc['nodes']]
    for sk in j['skins']:
        sk['joints'] = [nm[x] for x in sk['joints']]
        if 'skeleton' in sk: sk['skeleton'] = nm[sk['skeleton']]
    for a in j['animations']:
        ch = [c for c in a['channels'] if c['target']['node'] in nm]
        used = sorted({c['sampler'] for c in ch}); sm = {o: k for k, o in enumerate(used)}
        a['samplers'] = [a['samplers'][i] for i in used]
        for c in ch: c['sampler'] = sm[c['sampler']]; c['target']['node'] = nm[c['target']['node']]
        a['channels'] = ch

    def remap(arr_key, used):
        order = sorted(used); mp = {o: k for k, o in enumerate(order)}
        j[arr_key] = [j[arr_key][i] for i in order]; return mp
    mu = sorted({n['mesh'] for n in j['nodes'] if 'mesh' in n}); mmap = remap('meshes', set(mu))
    for n in j['nodes']:
        if 'mesh' in n: n['mesh'] = mmap[n['mesh']]
    matu = {p['material'] for m in j['meshes'] for p in m['primitives'] if 'material' in p}; matmap = remap('materials', matu)
    for m in j['meshes']:
        for p in m['primitives']:
            if 'material' in p: p['material'] = matmap[p['material']]
    texu = set()

    def walk_tex(d, f):
        for k, v in d.items():
            if isinstance(v, dict):
                if 'Texture' in k and 'index' in v: f(v)
                else: walk_tex(v, f)
    for m in j['materials']: walk_tex(m, lambda v: texu.add(v['index']))
    texmap = remap('textures', texu)
    for m in j['materials']: walk_tex(m, lambda v: v.__setitem__('index', texmap[v['index']]))
    imgmap = remap('images', {t['source'] for t in j['textures']})
    smu = {t['sampler'] for t in j['textures'] if 'sampler' in t}; smpmap = remap('samplers', smu)
    for t in j['textures']:
        t['source'] = imgmap[t['source']]
        if 'sampler' in t: t['sampler'] = smpmap[t['sampler']]
    au = set()
    for m in j['meshes']:
        for p in m['primitives']:
            au |= set(p['attributes'].values()); au |= {p['indices']} if 'indices' in p else set()
            for t in p.get('targets', []): au |= set(t.values())
    for a in j['animations']:
        for s in a['samplers']: au |= {s['input'], s['output']}
    for sk in j['skins']: au.add(sk['inverseBindMatrices'])
    amap = remap('accessors', au)
    for m in j['meshes']:
        for p in m['primitives']:
            p['attributes'] = {k: amap[v] for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = amap[p['indices']]
            if 'targets' in p: p['targets'] = [{k: amap[v] for k, v in t.items()} for t in p['targets']]
    for a in j['animations']:
        for s in a['samplers']: s['input'] = amap[s['input']]; s['output'] = amap[s['output']]
    for sk in j['skins']: sk['inverseBindMatrices'] = amap[sk['inverseBindMatrices']]
    old = j['bufferViews']; nb = bytearray(); nv = []; vm = {}

    def take(i):
        if i not in vm:
            b = dict(old[i]); o = b.get('byteOffset', 0)
            while len(nb) % 4: nb.append(0)
            b['byteOffset'] = len(nb); nb.extend(S.bin[o:o + b['byteLength']]); nv.append(b); vm[i] = len(nv) - 1
        return vm[i]
    for a in j['accessors']:
        if 'bufferView' in a: a['bufferView'] = take(a['bufferView'])
        if 'sparse' in a:
            for k in ('indices', 'values'): a['sparse'][k]['bufferView'] = take(a['sparse'][k]['bufferView'])
    for im in j['images']:
        if 'bufferView' in im: im['bufferView'] = take(im['bufferView'])
    j['bufferViews'] = nv; S.bin = nb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('solo'); ap.add_argument('couple'); ap.add_argument('out')
    ap.add_argument('--add', nargs='*', default=[]); ap.add_argument('--drop', nargs='*', default=[])
    a = ap.parse_args()
    S, C = G(a.solo), G(a.couple)
    check_same_skeleton(S, C)
    cap = lambda o: 'Outfit_Husband_' + o.capitalize()
    cx = C.j['scenes'][0]['extras']['outfits']['husband']['options']
    sx = S.j['scenes'][0]['extras']['outfits']['husband']['options']
    parent = S.parent_of(S.node_by_name('Outfit_Husband_Classic')); pname = S.j['nodes'][parent]['name']
    template = [o['id'] for o in sx if o['id'] not in ('classic',)]
    assert template, 'solo file has no morphing outfit to copy the seated curve from'
    tnode = {'parka': 'Parka_Shell'}[template[0]] if template[0] == 'parka' else None
    assert tnode, 'need a parka in the solo file as the weight-curve template (add before drop)'
    for o in a.add:
        assert not any(x['id'] == o for x in sx), o + ' already in solo file'
        new = import_outfit(S, C, cap(o), pname)
        print('added', o, len(new), 'nodes;', drive_seated_like(S, tnode, new), '(morph meshes, clips driven)')
        sx.append(next(x for x in cx if x['id'] == o))
    for o in a.drop:
        assert o != 'classic'
        r = S.node_by_name(cap(o)); S.j['nodes'][S.parent_of(r)]['children'].remove(r)
        S.j['scenes'][0]['extras']['outfits']['husband']['options'] = sx = [x for x in sx if x['id'] != o]
        print('dropped', o)
    sweep(S); S.save(a.out)
    print(a.out, round(len(open(a.out, 'rb').read()) / 1048576, 2), 'MB')


if __name__ == '__main__':
    main()
