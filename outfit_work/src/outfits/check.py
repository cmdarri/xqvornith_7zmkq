"""Count leg vertices that poke up through the garment lying on them, on every clip (reads the built GLB)."""
import sys, numpy as np
import os as _os
_D = _os.path.dirname(_os.path.abspath(__file__)); _REPO = _os.path.abspath(_D + '/../../..')
sys.path[:0] = [_D, _os.path.dirname(_D)]
from gltfkit import GLB, Anim, world_matrices
from geo import normals
g = GLB(sys.argv[1]); j = g.j
node = {n.get('name'): i for i, n in enumerate(g.nodes)}
CL = ['Both_Idle', 'Husband_Talks', 'Wife_Talks', 'Both_Talk', 'Husband_Waves', 'Wife_Waves', 'Both_Wave']
def posed(name, A, t):
    n = g.nodes[node[name]]; p = j['meshes'][n['mesh']]['primitives'][0]
    V = g.acc(p['attributes']['POSITION']).astype(float)
    if p.get('targets'):
        w = A.sample(node[name], 'weights', t, np.array([[0.0]])); V = V + float(np.ravel(w)[0]) * g.acc(p['targets'][0]['POSITION'])
    J = g.acc(p['attributes']['JOINTS_0']).astype(int); W = g.acc(p['attributes']['WEIGHTS_0'])
    sk = j['skins'][n['skin']]; ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    Wm = world_matrices(g, A, t, sk['joints']); M = np.array([Wm[x] @ ibm[k] for k, x in enumerate(sk['joints'])])
    B = np.einsum('vk,vkij->vij', W, M[J])
    return np.einsum('vij,vj->vi', B[:, :3, :3], V) + B[:, :3, 3], g.acc(p['indices']).ravel().reshape(-1, 3).astype(int)
def hits(P, V, T, sign, maxd):
    a = V[T[:, 0]]; e1 = V[T[:, 1]] - a; e2 = V[T[:, 2]] - a
    d = np.array([0, sign, 0.0]); h = np.cross(d, e2); det = np.sum(e1 * h, 1); ok = np.abs(det) > 1e-14
    a, e1, e2, h, f = a[ok], e1[ok], e2[ok], h[ok], 1 / det[ok]
    out = np.zeros(len(P), bool)
    for s0 in range(0, len(P), 128):
        sv = P[s0:s0 + 128, None] - a[None]; u = f * np.sum(sv * h, -1); q = np.cross(sv, e1[None])
        v = f * (q @ d); t = f * np.sum(e2[None] * q, -1)
        out[s0:s0 + 128] = ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < maxd)).any(1)
    return out
cases = [('husband classic', 'Classic_husband_trousers', ['Classic_husband_coat_vc', 'Classic_husband_rib']),
         ('wife classic', 'Classic_wife_trousers', ['Classic_wife_coat_vc', 'Classic_wife_rib']),
         ('husband parka', 'Parka_Trousers', ['Parka_Shell']),
         ('husband overcoat', 'Overcoat_Trousers', ['Overcoat_Shell']),
         ('wife wintercoat', 'Wintercoat_Trousers', ['Wintercoat_Shell'])]
ONLY = sys.argv[2:] 
for label, legs, garments in cases:
    if ONLY and not any(o in label for o in ONLY): continue
    worst = 0; total = 0; n = 0
    for c in CL:
        ai = [a['name'] for a in j['animations']].index(c); A = Anim(g, ai)
        for t in np.linspace(0.3, A.duration - 0.1, 3):
            L, LT = posed(legs, A, t); used = np.unique(LT); N = normals(L, LT)
            P = L[used]; up = np.abs(N[used][:, 1]) > 0.5
            gv = []; gt = []; o = 0
            for x in garments:
                V, T = posed(x, A, t); gv.append(V); gt.append(T + o); o += len(V)
            V, T = np.concatenate(gv), np.concatenate(gt)
            above = hits(P, V, T, 1.0, 0.5); below = hits(P, V, T, -1.0, 0.05)
            # a top-of-leg vertex with cloth just underneath it and none above it is poking through
            top = P[:, 1] > np.interp(0, [0], [0.45])
            poke = (~above) & below & up & top & ~hits(P - np.array([0, 0.06, 0]), V, T, -1.0, 0.0)
            k = int(poke.sum()); worst = max(worst, k); total += k; n += 1
    print(f'{label:16s} frames {n}   leg verts {len(P)}   poking through: worst {worst}, mean {total / n:.1f}')
