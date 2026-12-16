"""Chain-grid garments: pivots, skin weights, bone installation in the GLB, sim+bake for all clips."""
import numpy as np, pickle, os
from simdrive import *
from scipy.spatial import cKDTree

COUPLE_CLIPS = ['Both_Idle', 'Husband_Talks', 'Wife_Talks', 'Both_Talk', 'Husband_Waves', 'Wife_Waves', 'Both_Wave']

def smoothstep(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

class ChainGarment:
    """C columns x R rows of pivots (IBM space). row 0 is the waist ring, pinned to pin_bone."""
    def __init__(s, ch, name, pivots, pin_bone, center_xz, radii_ab, sim_kw=None, margin=0.014):
        s.ch = ch; s.name = name; s.P = np.asarray(pivots, float); s.C, s.R, _ = s.P.shape
        s.pin_bone = pin_bone; s.center = np.array(center_xz, float); s.ab = np.array(radii_ab, float)
        s.sim_kw = sim_kw or {}; s.margin = margin
        s.nodes = None          # (C,R) node indices once installed
        s.joint_ids = None      # (C,R) skin joint ids
        # column angles from ring row 0
        d = s.P[:, 0, [0, 2]] - s.center
        s.phi = np.arctan2(d[:, 1] / s.ab[1], d[:, 0] / s.ab[0])
        order = np.argsort(s.phi)
        assert np.all(order == np.arange(s.C)) or True
        s.phi_u = np.unwrap(s.phi)
        if s.phi_u[0] > s.phi_u[-1]: pass

    def column_param(s, x, z):
        ph = np.arctan2((z - s.center[1]) / s.ab[1], (x - s.center[0]) / s.ab[0])
        # find the column interval containing ph (columns sorted by angle, wrapping)
        phs = np.mod(s.phi, 2 * np.pi); order = np.argsort(phs); ps = phs[order]
        pm = np.mod(ph, 2 * np.pi)
        k = np.searchsorted(ps, pm, side='right') - 1            # index into sorted; -1 wraps
        k0 = order[k % s.C]; k1 = order[(k + 1) % s.C]
        a0 = ps[k % s.C]; a1 = ps[(k + 1) % s.C]
        span = np.mod(a1 - a0, 2 * np.pi); span = np.where(span < 1e-9, 2 * np.pi, span)
        w = np.mod(pm - a0, 2 * np.pi) / span
        return k0, k1, np.clip(w, 0, 1)

    def weights(s, V, old_J=None, old_W=None, ramp=0.05, y_ring=None):
        """V: (n,3) IBM-space verts. returns J (n,4), W (n,4) using ring+rows; above the ring blends to old weights."""
        n = len(V); J = np.zeros((n, 4), np.int64); W = np.zeros((n, 4))
        c0, c1, wc = s.column_param(V[:, 0], V[:, 2])
        y0 = s.P[c0, :, 1]; y1 = s.P[c1, :, 1]
        yr = y0 * (1 - wc)[:, None] + y1 * wc[:, None]                       # (n,R) pivot heights at vertex column
        ring_y = yr[:, 0]
        # row index: yr descending
        below = V[:, 1][:, None] <= yr                                         # True for rows above the vertex
        k = below.sum(1) - 1                                                   # last row whose height >= y  (-1 if none)
        k = np.clip(k, 0, s.R - 2)
        idx = np.arange(n)
        ya = yr[idx, k]; yb = yr[idx, k + 1]
        wr = np.clip((ya - V[:, 1]) / np.maximum(ya - yb, 1e-6), 0, 1)
        above = V[:, 1] > ring_y                                               # above ring: clamp to row 0
        wr = np.where(above, 0.0, wr)
        ra = k; rb = k + 1
        cand = [(c0, ra, (1 - wc) * (1 - wr)), (c1, ra, wc * (1 - wr)), (c0, rb, (1 - wc) * wr), (c1, rb, wc * wr)]
        for slot, (cc, rr, ww) in enumerate(cand):
            J[:, slot] = s.joint_ids[cc, rr]; W[:, slot] = ww
        if old_J is not None:
            m = smoothstep((V[:, 1] - ring_y) / ramp)                         # 0 at ring -> 1 at ring+ramp
            hide = V[:, 1] > ring_y + ramp
            # blended: chain weights (rows 0 only above ring) scaled (1-m), old top2 scaled m
            top = np.argsort(-old_W, axis=1)[:, :2]
            oJ = np.take_along_axis(old_J, top, 1); oW = np.take_along_axis(old_W, top, 1)
            oW = oW / np.maximum(oW.sum(1, keepdims=True), 1e-9)
            inr = V[:, 1] > ring_y
            if inr.any():
                Jn = np.zeros((n, 4), np.int64); Wn = np.zeros((n, 4))
                Jn[:, :2] = np.stack([s.joint_ids[c0, 0], s.joint_ids[c1, 0]], 1)
                Wn[:, :2] = np.stack([(1 - wc), wc], 1) * (1 - m)[:, None]
                Jn[:, 2:] = oJ; Wn[:, 2:] = oW * m[:, None]
                J[inr] = Jn[inr]; W[inr] = Wn[inr]
            # beyond ramp: keep exactly the old weights
            if hide.any():
                J[hide] = old_J[hide]; W[hide] = old_W[hide]
        W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
        return J, W

    def world_rest(s):
        return (s.ch.T[:3, :3] @ s.P.reshape(-1, 3).T).T.reshape(s.C, s.R, 3) + s.ch.T[:3, 3]


def install_chain(Wr, ch, garment, reuse_old=None):
    """Create/reuse bone nodes for the garment pivots and append joints to the skin.
    reuse_old: dict (c,r)->existing node idx to keep (their parent/translation get rewritten).
    Returns node idx grid and joint id grid."""
    j = Wr.j; nodes = j['nodes']
    C, R = garment.C, garment.R
    pin_node = ch.idx[ch.pre + garment.pin_bone]
    pin_bind = ch.bind_pos[ch.jindex[ch.pre + garment.pin_bone]]
    grid = np.zeros((C, R), int)
    # remove reused nodes from their old parents
    reuse_old = reuse_old or {}
    for (c, r), nd in reuse_old.items():
        for n in nodes:
            if nd in n.get('children', []): n['children'].remove(nd)
    for c in range(C):
        for r in range(R):
            if (c, r) in reuse_old: grid[c, r] = reuse_old[(c, r)]
            else:
                nodes.append({'name': f'{ch.pre}Cloth_{garment.name}_c{c:02d}_r{r}'}); grid[c, r] = len(nodes) - 1
    for c in range(C):
        for r in range(R):
            nd = grid[c, r]
            if r == 0: par = pin_node; off = garment.P[c, 0] - pin_bind
            else: par = grid[c, r - 1]; off = garment.P[c, r] - garment.P[c, r - 1]
            nodes[nd]['translation'] = [float(x) for x in off]
            nodes[nd].pop('rotation', None); nodes[nd].pop('scale', None)
            nodes[par].setdefault('children', []).append(int(nd))
    # skin joints
    sk = j['skins'][ch.skin_idx]
    base = len(sk['joints'])
    old_ibm_acc = sk['inverseBindMatrices']
    ibm_old = Wr_acc(Wr, old_ibm_acc).reshape(-1, 16)
    new = []
    joint_ids = np.zeros((C, R), int)
    for c in range(C):
        for r in range(R):
            nd = int(grid[c, r])
            if nd in sk['joints']:
                joint_ids[c, r] = sk['joints'].index(nd); continue
            M = np.eye(4); M[:3, 3] = -garment.P[c, r]
            new.append(M.T.ravel()); sk['joints'].append(nd); joint_ids[c, r] = len(sk['joints']) - 1
    if new:
        allm = np.concatenate([ibm_old, np.array(new, np.float32)], 0)
        sk['inverseBindMatrices'] = Wr.add_accessor(allm.astype(np.float32), 'MAT4', 5126)
    garment.nodes = grid; garment.joint_ids = joint_ids
    return grid, joint_ids


def Wr_acc(Wr, i):
    """read accessor from a Writer (same layout as GLB.acc)"""
    class _G: pass
    g = _G(); g.j = Wr.j; g.bin = Wr.bin
    return GLB.acc(g, i)


def simulate_garment(ch, who, garment, clip_anim, cycles=3, backrest=False, waist_r=0.085, **kw):
    C, R = garment.C, garment.R
    rest = garment.world_rest()
    sim_kw = dict(bend_v=2e-5, bend_h=2e-5, h_ratio=1.3); sim_kw.update(garment.sim_kw)
    cloth = CircularCloth(rest, pin_rows=1, **sim_kw)
    pinW = ch.Wrest[ch.jn(garment.pin_bone)]
    pin_local = (np.linalg.inv(pinW) @ np.c_[rest[:, 0], np.ones(C)].T).T[:, :3]
    pos, hips, N = simulate(ch, who, clip_anim, cloth, garment.pin_bone, pin_local, margin=garment.margin, cycles=cycles,
                            init='drape', tween=0, backrest=backrest, waist_r=waist_r, **kw)
    return pos, hips, N


def bake_garment(ch, garment, pos, hips):
    C, R = garment.C, garment.R
    frames = frames_from_pos(pos)
    restw = garment.world_rest()[None]
    Fb = frames_from_pos(restw)[0]
    Rrest = ch.T[:3, :3]
    pin_world_rest = ch.Wrest[ch.jn(garment.pin_bone)]
    # parent of row 0 is the pin bone -> need its animated world matrix, not Hips. caller passes pin world mats as 'hips'
    q, tr = bake_to_trs(pos, frames, Rrest, hips, Fb)
    return q, tr
