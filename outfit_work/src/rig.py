"""Character rig helpers for couple_studio.glb: joints, FK, CPU skinning."""
import numpy as np
from gltfkit import *

BODY_JOINTS = ['Hips','Spine','Spine1','Spine2','Neck','Head','HeadTop_End',
               'LeftShoulder','LeftArm','LeftForeArm','LeftHand','RightShoulder','RightArm','RightForeArm','RightHand',
               'LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase','LeftToe_End',
               'RightUpLeg','RightLeg','RightFoot','RightToeBase','RightToe_End']

class Character:
    def __init__(s, g, who):
        s.g = g; s.who = who
        s.pre = '' if who == 'husband' else 'Wife_'
        s.skin_idx = 0 if who == 'husband' else 1
        s.body_mesh_node = 256 if who == 'husband' else 328
        s.face_node = 257 if who == 'husband' else 329
        s.hair_node = 258 if who == 'husband' else 330
        N = g.nodes; j = g.j
        s.idx = {n['name']: i for i, n in enumerate(N)}
        sk = j['skins'][s.skin_idx]
        s.joint_nodes = list(sk['joints'])
        s.joint_names = [N[x]['name'] for x in s.joint_nodes]
        s.jindex = {n: k for k, n in enumerate(s.joint_names)}
        s.ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).copy()  # column-vector convention
        Wrest = world_matrices(g, None, 0)
        s.Wrest = Wrest
        hips = s.idx[s.pre + 'Hips']
        s.T = Wrest[hips] @ s.ibm[s.jindex[s.pre + 'Hips']]          # rest placement of IBM space into world
        s.Tinv = np.linalg.inv(s.T)
        # bind position of every joint in IBM space
        s.bind_pos = np.array([np.linalg.inv(m)[:3, 3] for m in s.ibm])
        s.hips_ibm = s.bind_pos[s.jindex[s.pre + 'Hips']].copy()
        s.root_node = s.g.parent[hips]

    def jn(s, name):
        return s.idx[s.pre + name]

    def bp(s, name):
        return s.bind_pos[s.jindex[s.pre + name]]

    def check_rest(s):
        err = 0
        for k, n in enumerate(s.joint_nodes):
            M = s.Wrest[n] @ s.ibm[k]
            err = max(err, np.abs(M - s.T).max())
        return err

    def joint_world(s, anim, t, names=None, blend=None):
        """world matrices for named body joints. blend=(anim0,t0,alpha): lerp between rest TRS and anim pose"""
        nodes = [s.idx[s.pre + n] for n in (names or BODY_JOINTS)]
        if blend is None:
            return world_matrices(s.g, anim, t, nodes)
        alpha = blend
        return world_matrices_blend(s.g, anim, t, alpha, nodes)


def world_matrices_blend(g, anim, t, alpha, nodes_subset):
    """pose = lerp(rest TRS, anim TRS at t, alpha)"""
    W = {}
    def get(i):
        if i in W: return W[i]
        t0, r0, s0 = g.local_trs(i)
        if alpha > 0 and anim is not None:
            ta = anim.sample(i, 'translation', t, t0); ra = anim.sample(i, 'rotation', t, r0); sa = anim.sample(i, 'scale', t, s0)
            t0 = t0 * (1 - alpha) + ta * alpha; r0 = slerp(r0, ra, alpha); s0 = s0 * (1 - alpha) + sa * alpha
        L = trs2mat(t0, r0, s0); p = g.parent.get(i)
        W[i] = (get(p) @ L) if p is not None else L
        return W[i]
    for i in nodes_subset: get(i)
    return W


def skin_vertices(ch, P, J, Wt, Wjoint_by_name_or_node, joint_matrix_cache=None):
    """LBS of IBM-space verts P (n,3) with joints J (n,4 -> indices into skin joint list) and weights Wt.
    Wjoint: dict node->world 4x4 (must contain all used joint nodes)."""
    out = np.zeros((len(P), 3))
    used = np.unique(J[Wt > 0])
    cache = {}
    for k in used:
        n = ch.joint_nodes[k]
        cache[k] = Wjoint_by_name_or_node[n] @ ch.ibm[k]
    Ph = np.concatenate([P, np.ones((len(P), 1))], 1)
    for slot in range(J.shape[1]):
        w = Wt[:, slot]
        if not (w > 0).any(): continue
        for k in np.unique(J[:, slot][w > 0]):
            sel = (J[:, slot] == k) & (w > 0)
            out[sel] += w[sel, None] * (Ph[sel] @ cache[k][:3].T)
    return out


def read_prims(g, node, mat_names=None):
    j = g.j; n = g.nodes[node]; m = j['meshes'][n['mesh']]
    out = []
    for p in m['primitives']:
        mat = j['materials'][p['material']]['name']
        if mat_names and mat not in mat_names: continue
        d = {k: g.acc(v) for k, v in p['attributes'].items()}
        d['idx'] = g.acc(p['indices']).ravel().astype(np.int64)
        d['mat'] = p['material']; d['matname'] = mat
        d['JOINTS_0'] = d['JOINTS_0'].astype(np.int64)
        out.append(d)
    return out
