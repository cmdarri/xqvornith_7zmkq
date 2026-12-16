"""Shared character/pose helpers for the outfit build."""
import os as _os, sys
_D = _os.path.dirname(_os.path.abspath(__file__)); _REPO = _os.path.abspath(_D + '/../../..')
sys.path[:0] = [_D, _os.path.dirname(_D)]
import numpy as np
from gltfkit import GLB, Anim, world_matrices, Writer
from rig import Character, read_prims
REPO = _REPO
SRC = REPO + '/models/couple_studio.glb'
TEX = REPO + '/outfit_work/textures'
CLIPS = ['Both_Idle', 'Husband_Talks', 'Wife_Talks', 'Both_Talk', 'Husband_Waves', 'Wife_Waves', 'Both_Wave']
REF_CLIP, REF_T = 'Both_Idle', 2.0
g = GLB(SRC)
anims = {a['name']: Anim(g, i) for i, a in enumerate(g.j['animations'])}
CHAIR = {'husband': (np.array([-0.31, 0, -2.14]), 14.0), 'wife': (np.array([0.67, 0, -2.14]), -14.0)}

class Ch(Character):
    def __init__(s, who):
        super().__init__(g, who)
        s.prims = {p['matname']: p for p in read_prims(g, s.body_mesh_node)}
        s.M_ref = s.skin_mats(REF_CLIP, REF_T)
        s.M_rest = s.skin_mats(None, 0)
        yaw = np.radians(CHAIR[who][1])
        s.fwd = np.array([np.sin(yaw), 0, np.cos(yaw)]); s.side = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    def skin_mats(s, clip, t):
        W = world_matrices(g, anims[clip] if clip else None, t, s.joint_nodes)
        return np.array([W[n] @ s.ibm[k] for k, n in enumerate(s.joint_nodes)])
    def joints_at(s, names, clip=REF_CLIP, t=REF_T):
        nodes = [s.jn(n) for n in names]
        W = world_matrices(g, anims[clip] if clip else None, t, nodes)
        return {n: W[s.jn(n)][:3, 3].copy() for n in names}
    def blend(s, J, W, M):
        return np.einsum('vk,vkij->vij', W, M[J])
    def to_world(s, P, J, W, M=None):
        B = s.blend(J, W, s.M_ref if M is None else M)
        return np.einsum('vij,vj->vi', B[:, :3, :3], P) + B[:, :3, 3]
    def from_world(s, Pw, J, W, M=None):
        B = s.blend(J, W, s.M_ref if M is None else M)
        return np.linalg.solve(B[:, :3, :3], (Pw - B[:, :3, 3])[..., None])[..., 0]
    def jid(s, name): return s.jindex[s.pre + name]
    def rigid(s, n, name):
        J = np.zeros((n, 4), np.int64); W = np.zeros((n, 4)); J[:, 0] = s.jid(name); W[:, 0] = 1; return J, W
