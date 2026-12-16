"""GLB editing ops shared by all outfit builders."""
import sys; sys.path.insert(0,'/home/claude/work')
from chains import *

def set_prim_skin(Wr, prim, J, Wt):
    prim['attributes']['JOINTS_0'] = Wr.add_accessor(J.astype(np.uint16), 'VEC4', 5123, target=34962)
    prim['attributes']['WEIGHTS_0'] = Wr.add_accessor(Wt.astype(np.float32), 'VEC4', 5126, target=34962)

def body_prims(Wr, ch):
    m = Wr.j['meshes'][Wr.j['nodes'][ch.body_mesh_node]['mesh']]
    return m['primitives']

def patch_clip_channels(Wr, ch, clip_name, garment, q, tr, N):
    """write baked rotation/translation for every bone of garment into the clip (replace existing channels or add)"""
    j = Wr.j
    a = [x for x in j['animations'] if x['name'] == clip_name][0]
    times = (np.arange(N + 1) / FPS).astype(np.float32)
    tin = Wr.add_accessor(times, 'SCALAR', 5126, minmax=True)
    chan_of = {(c['target']['node'], c['target']['path']): k for k, c in enumerate(a['channels'])}
    for c in range(garment.C):
        for r in range(garment.R):
            node = int(garment.nodes[c, r])
            for path, arr, typ in (('rotation', q[:, c, r], 'VEC4'), ('translation', tr[:, c, r], 'VEC3')):
                acc = Wr.add_accessor(arr.astype(np.float32), typ, 5126)
                smp = {'input': tin, 'output': acc, 'interpolation': 'LINEAR'}
                key = (node, path)
                if key in chan_of:
                    sm = a['channels'][chan_of[key]]['sampler']; a['samplers'][sm] = smp
                else:
                    a['samplers'].append(smp)
                    a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': node, 'path': path}})
                    chan_of[key] = len(a['channels']) - 1
