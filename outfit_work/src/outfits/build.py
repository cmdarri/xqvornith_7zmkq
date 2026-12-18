"""Assemble parts into a studio GLB: outfit nodes, materials, morph drapes, clip weight tracks, lossless repack."""
import os, io, json, struct, copy
from base import *
from geo import normals

CLASSIC_SHARED = {'skin_vc'}   # stays in Body for every outfit
GROUP = {('husband', 'classic'): 'Outfit_Husband_Classic', ('husband', 'parka'): 'Outfit_Husband_Parka', ('husband', 'overcoat'): 'Outfit_Husband_Overcoat',
         ('wife', 'classic'): 'Outfit_Wife_Classic', ('wife', 'granny'): 'Outfit_Wife_Granny', ('wife', 'wintercoat'): 'Outfit_Wife_Wintercoat'}
LABEL = {'classic': 'Classic coat', 'parka': 'Parka + khussa', 'granny': 'Granny dress', 'overcoat': 'Black overcoat + fur hat', 'wintercoat': 'Striped coat + fur hat'}

def part(who, outfit, name, V, T, mat, J, W, UV=None, seated=None, color=None, N=None):
    return dict(who=who, outfit=outfit, name=name, V=V, T=T, mat=mat, J=J, W=W, UV=UV, seated=seated, color=color, N=N)

class Builder:
    def __init__(s, chars):
        s.ch = chars; s.wr = Writer(g); s.j = s.wr.j
        s.j.setdefault('samplers', []); s.j['samplers'].append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
        s.sampler = len(s.j['samplers']) - 1
        s.mats = {}; s.imgs = {}; s.groups = {}; s.morph_nodes = []; s.part_mesh = {}
    def tex(s, fname):
        if fname not in s.imgs:
            im = s.wr.add_image(open(f'{TEX}/{fname}', 'rb').read())
            s.j['images'][im]['name'] = fname[:-4]
            s.j['textures'].append({'source': im, 'sampler': s.sampler}); s.imgs[fname] = len(s.j['textures']) - 1
        return s.imgs[fname]
    def material(s, spec):
        key = spec['name']
        if key in s.mats: return s.mats[key]
        pbr = {'baseColorFactor': list(spec.get('color', (1, 1, 1))) + [1.0], 'roughnessFactor': spec.get('rough', 0.85), 'metallicFactor': spec.get('metal', 0.0)}
        m = {'name': key, 'pbrMetallicRoughness': pbr, 'doubleSided': bool(spec.get('double', False))}
        if spec.get('tex'): pbr['baseColorTexture'] = {'index': s.tex(spec['tex'])}
        if spec.get('normal'): m['normalTexture'] = {'index': s.tex(spec['normal']), 'scale': spec.get('nscale', 1.0)}
        if spec.get('mr'): pbr['metallicRoughnessTexture'] = {'index': s.tex(spec['mr'])}
        s.j['materials'].append(m); s.mats[key] = len(s.j['materials']) - 1; return s.mats[key]
    def group(s, who, outfit):
        k = (who, outfit)
        if k not in s.groups:
            ch = s.ch[who]
            s.j['nodes'].append({'name': GROUP[k], 'children': [], 'extras': {'outfit_character': who, 'outfit_id': outfit}})
            s.groups[k] = len(s.j['nodes']) - 1
            s.j['nodes'][g.parent[ch.body_mesh_node]]['children'].append(s.groups[k])
        return s.j['nodes'][s.groups[k]]
    def add_node(s, who, outfit, name, mesh):
        ch = s.ch[who]
        s.j['nodes'].append({'name': name, 'mesh': mesh, 'skin': ch.skin_idx})
        n = len(s.j['nodes']) - 1; s.group(who, outfit)['children'].append(n); return n
    def add_part(s, p):
        ch = s.ch[p['who']]; wr = s.wr; V = np.asarray(p['V'], float); T = np.asarray(p['T'], np.int64)
        N = p['N'] if p['N'] is not None else normals(V, T)
        at = {'POSITION': wr.add_accessor(V, 'VEC3', 5126, 34962, minmax=True), 'NORMAL': wr.add_accessor(N, 'VEC3', 5126, 34962),
              'JOINTS_0': wr.add_accessor(p['J'], 'VEC4', 5123, 34962), 'WEIGHTS_0': wr.add_accessor(p['W'], 'VEC4', 5126, 34962)}
        if p['UV'] is not None: at['TEXCOORD_0'] = wr.add_accessor(p['UV'], 'VEC2', 5126, 34962)
        if p['color'] is not None: at['COLOR_0'] = wr.add_accessor(p['color'], 'VEC4' if p['color'].shape[1] == 4 else 'VEC3', 5126, 34962)
        prim = {'attributes': at, 'indices': wr.add_accessor(T.reshape(-1, 1), 'SCALAR', 5125, 34963),
                'material': p['mat'] if isinstance(p['mat'], int) else s.material(p['mat'])}
        mesh = {'name': p['name'], 'primitives': [prim]}
        if p['seated'] is not None:
            S = ch.from_world(p['seated'], p['J'], p['W'])
            prim['targets'] = [{'POSITION': wr.add_accessor(S - V, 'VEC3', 5126, 34962, minmax=True), 'NORMAL': wr.add_accessor(normals(S, T) - N, 'VEC3', 5126, 34962)}]
            mesh['weights'] = [0.0]; mesh['extras'] = {'targetNames': ['seated']}
        s.j['meshes'].append(mesh); s.part_mesh[p['name']] = len(s.j['meshes']) - 1
        n = s.add_node(p['who'], p['outfit'], p['name'], len(s.j['meshes']) - 1)
        if p['seated'] is not None: s.morph_nodes.append(n)
    def clone_part(s, who, outfit, src_name, new_name):
        """same geometry (shared accessors, incl. the seated morph target) as an existing part, in another outfit group"""
        m = copy.deepcopy(s.j['meshes'][s.part_mesh[src_name]]); m['name'] = new_name
        s.j['meshes'].append(m); n = s.add_node(who, outfit, new_name, len(s.j['meshes']) - 1)
        if m.get('weights'): s.morph_nodes.append(n)
    def reuse_prims(s, who, outfit, name, prims):
        for k, pr in enumerate(prims):
            mn = s.j['materials'][pr['material']]['name']
            s.j['meshes'].append({'name': f'{name}_{mn}', 'primitives': [copy.deepcopy(pr)]})
            s.add_node(who, outfit, f'{name}_{mn}', len(s.j['meshes']) - 1)
    def finish(s, path, drop_bones=()):
        j = s.j
        for m_ in j['materials']:
            if m_.get('name') in ('coat_vc', 'rib'): m_['doubleSided'] = True
        for who, ch in s.ch.items():
            m = j['meshes'][j['nodes'][ch.body_mesh_node]['mesh']]
            m['primitives'] = [p for p in m['primitives'] if j['materials'][p['material']]['name'] in CLASSIC_SHARED]
        for a in j['animations']:
            if a['name'] not in CLIPS: continue
            keep = [c for c in a['channels'] if not any(k in j['nodes'][c['target']['node']].get('name', '') for k in drop_bones)]
            used = sorted({c['sampler'] for c in keep}); rm = {o: i for i, o in enumerate(used)}
            a['samplers'] = [a['samplers'][i] for i in used]
            for c in keep: c['sampler'] = rm[c['sampler']]
            a['channels'] = keep
            dur = anims[a['name']].duration
            if s.morph_nodes:
                ti = s.wr.add_accessor(np.array([0, dur], np.float32), 'SCALAR', 5126, minmax=True)
                to = s.wr.add_accessor(np.ones(2, np.float32), 'SCALAR', 5126)
                for n in s.morph_nodes:
                    a['samplers'].append({'input': ti, 'output': to, 'interpolation': 'LINEAR'})
                    a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': n, 'path': 'weights'}})
        sc = j['scenes'][j.get('scene', 0)]
        sc.setdefault('extras', {})['outfits'] = {who: {'default': 'classic', 'options': [{'id': o, 'label': LABEL[o], 'node': GROUP[(who, o)]} for (w, o) in s.groups if w == who]} for who in s.ch}
        s.repack(); s.wr.save(path)
    def repack(s):
        """drop unreferenced accessors / bufferViews (lossless)"""
        j = s.j; acc = j['accessors']; used = set()
        for m in j['meshes']:
            for pr in m['primitives']:
                used |= set(pr['attributes'].values())
                if 'indices' in pr: used.add(pr['indices'])
                for t in pr.get('targets', []): used |= set(t.values())
        for a in j['animations']:
            for sm in a['samplers']: used |= {sm['input'], sm['output']}
        for sk in j['skins']: used.add(sk['inverseBindMatrices'])
        order = sorted(used); amap = {o: i for i, o in enumerate(order)}
        for m in j['meshes']:
            for pr in m['primitives']:
                pr['attributes'] = {k: amap[v] for k, v in pr['attributes'].items()}
                if 'indices' in pr: pr['indices'] = amap[pr['indices']]
                pr_t = [{k: amap[v] for k, v in t.items()} for t in pr.get('targets', [])]
                if pr_t: pr['targets'] = pr_t
        for a in j['animations']:
            for sm in a['samplers']: sm['input'] = amap[sm['input']]; sm['output'] = amap[sm['output']]
        for sk in j['skins']: sk['inverseBindMatrices'] = amap[sk['inverseBindMatrices']]
        acc = [acc[i] for i in order]; j['accessors'] = acc
        old = j['bufferViews']; ob = s.wr.bin; nb = bytearray(); nv = []; vmap = {}
        def take(i):
            if i not in vmap:
                b = dict(old[i]); o = b.get('byteOffset', 0)
                while len(nb) % 4: nb.append(0)
                b['byteOffset'] = len(nb); nb.extend(ob[o:o + b['byteLength']]); nv.append(b); vmap[i] = len(nv) - 1
            return vmap[i]
        for a in acc:
            if 'bufferView' in a: a['bufferView'] = take(a['bufferView'])
            if 'sparse' in a:
                for k in ('indices', 'values'): a['sparse'][k]['bufferView'] = take(a['sparse'][k]['bufferView'])
        for im in j['images']:
            if 'bufferView' in im: im['bufferView'] = take(im['bufferView'])
        j['bufferViews'] = nv; s.wr.bin = nb
