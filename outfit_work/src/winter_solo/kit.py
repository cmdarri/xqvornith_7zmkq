import os
"""Winter wardrobe for the solo Narator studio: reuses the repo's outfit Kit, but measures and skins against the solo file's
classic coat, so new garments follow the same simulated Cloth_Coat bones and the same 'seated' drape morph."""
from common import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outfits'))
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
from rig import Character
from gltfkit import Anim, world_matrices
import winter
from winter import Kit
from geo import normals, sheet, surf_uv, transfer_weights, smoothstep, sweep, path_frames, ray_radii, fill_smooth, arm_uv, merge

TEXD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tex')
G = GLB(SRC)
winter.g = G
ANIM_SIT = Anim(G, [a['name'] for a in G.j['animations']].index('SitIdle'))
NODE = {n['name']: i for i, n in enumerate(G.j['nodes']) if 'name' in n}

def node_prim(name):
    p = G.j['meshes'][G.j['nodes'][NODE[name]]['mesh']]['primitives'][0]
    d = {k: G.acc(v) for k, v in p['attributes'].items()}
    d['idx'] = G.acc(p['indices']).ravel().astype(np.int64)
    d['JOINTS_0'] = d['JOINTS_0'].astype(np.int64)
    d['seated'] = G.acc(p['targets'][0]['POSITION']) if p.get('targets') else np.zeros_like(d['POSITION'])
    d['mat'] = p['material']
    return d

PR = {k: node_prim('Classic_husband_' + k) for k in ('coat_vc', 'rib', 'shirt', 'lapel', 'sleeve', 'cuff', 'skin', 'trousers')}
body = G.j['meshes'][G.j['nodes'][NODE['Body']]['mesh']]['primitives'][0]
PR['skin_vc'] = {k: G.acc(v) for k, v in body['attributes'].items()}
PR['skin_vc']['JOINTS_0'] = PR['skin_vc']['JOINTS_0'].astype(np.int64)

# cloth source = coat + hem band
SRC_V = np.concatenate([PR['coat_vc']['POSITION'], PR['rib']['POSITION']])
SRC_J = np.concatenate([PR['coat_vc']['JOINTS_0'], PR['rib']['JOINTS_0']])
SRC_W = np.concatenate([PR['coat_vc']['WEIGHTS_0'], PR['rib']['WEIGHTS_0']])
SRC_D = np.concatenate([PR['coat_vc']['seated'], PR['rib']['seated']])
TREE = cKDTree(SRC_V)

def drape_delta(V, k=8):
    d, i = TREE.query(V, k=k); w = 1.0 / (d + 0.006) ** 2; w /= w.sum(1, keepdims=True)
    return (SRC_D[i] * w[..., None]).sum(1)

class Ch(Character):
    def jid(s, name): return s.jindex[name]
    def rigid(s, n, name):
        J = np.zeros((n, 4), np.int64); W = np.zeros((n, 4)); J[:, 0] = s.jid(name); W[:, 0] = 1; return J, W

def M(name, tex=None, color=None, rough=0.9, metal=0.0, nscale=1.0, alpha=None, double=True):
    return dict(name=name, tex=tex, color=color, rough=rough, metal=metal, nscale=nscale, alpha=alpha, double=double)

class Wardrobe(Kit):
    def __init__(s, outfit, Y_H, TOP=1.352, off=0.009):
        s.who, s.outfit, s.out, s.Y_H, s.TOP, s.Y_W = 'husband', outfit, [], Y_H, TOP, 0.945
        s.ch = ch = Ch(G, 'husband'); ch.prims = PR
        hip = ch.bp('Hips'); s.cx, s.cz = hip[0], hip[2]
        s.src = dict(POSITION=SRC_V, JOINTS_0=SRC_J, WEIGHTS_0=SRC_W); s.nk = PR['skin_vc']
        VV = []; TT = []; o = 0
        for m in ('coat_vc', 'rib', 'shirt', 'lapel'):
            p = PR[m]; VV.append(p['POSITION']); TT.append(p['idx'].reshape(-1, 3) + o); o += len(p['POSITION'])
        CV, CT = np.concatenate(VV), np.concatenate(TT)
        s.th = th = np.linspace(-np.pi, np.pi, 145); s.ys = ys = np.linspace(Y_H, TOP, 96)
        RR = ray_radii(CV, CT, s.cx, s.cz, th[:-1], ys); RR = fill_smooth(RR, 3.0, 1.6); s.RR = np.r_[RR, RR[:1]]
        s.off = off
        s.chains = []      # spring-bone chains to install: dict(name,parent,pts,kind)

    def jid(s, name): return s.ch.jindex[name]

    def add(s, name, V, T, mat, J, W, UV, seated=None, color=None, N=None):
        s.out.append(dict(name=name, V=np.asarray(V, float), T=np.asarray(T, np.int64), mat=mat, J=J, W=W, UV=UV, seated=seated, N=N, chain=None))

    def garment(s, name, P, mat, tile, off=None, drape=True, flip=False, tf=None):
        V, T = sheet(P, flip)
        J, W = transfer_weights(V, SRC_V, SRC_J, SRC_W)
        D = s.seated_delta(V, J, W, T) if drape else None
        s.add(name, V, T, mat, J, W, surf_uv(P, tile), D if D is not None and np.abs(D[0]).max() > 1e-4 else None)

    # ---- seated shape: the classic coat's own seated surface as a smooth (angle, height) sheet, garments layered on its normals
    def seated_sheet(s):
        if hasattr(s, '_sheet'): return s._sheet
        ch = s.ch; a = ANIM_SIT
        W_ = world_matrices(G, a, 1.0, ch.joint_nodes)
        s._M = np.array([W_[n] @ ch.ibm[k] for k, n in enumerate(ch.joint_nodes)])
        P = SRC_V + SRC_D
        B = np.einsum('vk,vkij->vij', SRC_W, s._M[SRC_J])
        posed = np.einsum('vij,vj->vi', B[:, :3, :3], P) + B[:, :3, 3]
        H = s._M[ch.jindex['Hips']]
        disp = posed - (SRC_V @ H[:3, :3].T + H[:3, 3])
        sth = np.arctan2(SRC_V[:, 0] - s.cx, SRC_V[:, 2] - s.cz); sy = SRC_V[:, 1]
        th = np.linspace(-np.pi, np.pi, 121)[:-1]; ys = np.linspace(s.Y_H - 0.004, 1.08, 90)
        D = np.zeros((120, 90, 3))
        for i, t in enumerate(th):
            dt = np.angle(np.exp(1j * (sth - t))) * 0.15
            for j_, y in enumerate(ys):
                d2 = dt ** 2 + (sy - y) ** 2
                w = np.exp(-(d2 - d2.min()) / (2 * 0.024 ** 2)); D[i, j_] = (w[:, None] * disp).sum(0) / w.sum()
        T_, Y = np.meshgrid(th, ys, indexing='ij')
        base = s.ring(T_, Y, 0.0) @ H[:3, :3].T + H[:3, 3] + D
        base = gaussian_filter(base, (1.3, 1.3, 0), mode=('wrap', 'nearest', 'nearest'))
        dth = np.roll(base, -1, 0) - np.roll(base, 1, 0); dy = np.gradient(base, axis=1)
        N = np.cross(dth, dy); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        N = gaussian_filter(N, (1.5, 1.5, 0), mode=('wrap', 'nearest', 'nearest')); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        s._sheet = (base, N, ys)
        return s._sheet

    def seated_delta(s, V, J, W, T, lift=0.0):
        if V[:, 1].min() > 1.02: return None
        base, N, ys = s.seated_sheet()
        th = np.arctan2(V[:, 0] - s.cx, V[:, 2] - s.cz); r = np.hypot(V[:, 0] - s.cx, V[:, 2] - s.cz)
        ft = (th + np.pi) / (2 * np.pi) * 120; fy = np.clip(np.interp(V[:, 1], ys, np.arange(len(ys))), 0, len(ys) - 1)
        pos = np.stack([map_coordinates(base[..., k], [ft, fy], order=1, mode='grid-wrap') for k in range(3)], 1)
        nn = np.stack([map_coordinates(N[..., k], [ft, fy], order=1, mode='grid-wrap') for k in range(3)], 1)
        extra = r - s.body_r(th, np.clip(V[:, 1], s.Y_H, s.TOP))
        target = pos + nn * (extra + lift)[:, None]
        B = np.einsum('vk,vkij->vij', W / W.sum(1, keepdims=True), s._M[J])
        posed = np.einsum('vij,vj->vi', B[:, :3, :3], V) + B[:, :3, 3]
        k = smoothstep((1.02 - V[:, 1]) / 0.10)
        target = posed + (target - posed) * k[:, None]
        delta = np.linalg.solve(B[:, :3, :3], (target - B[:, :3, 3])[..., None])[..., 0] - V
        # normals: take them from the posed shape, then carry them back through the skin so they light correctly
        nb = np.linalg.solve(B[:, :3, :3], normals(target, T)[..., None])[..., 0]
        nb /= np.linalg.norm(nb, axis=1, keepdims=True) + 1e-12
        nd = (nb - normals(V, T)) * k[:, None]
        return delta, nd

    def fold_collar(s, mat, tile, a_gap, name, width=0.056, drop=0.052, thick=0.008):
        t = np.linspace(a_gap, 2 * np.pi - a_gap, 121); v = np.linspace(0, 1, 14)
        A, K = np.meshgrid(t, v, indexing='ij')
        NV = s.nk['POSITION']; sel = (NV[:, 1] > 1.34) & (NV[:, 1] < 1.40)
        nr = np.percentile(np.hypot(NV[sel, 0] - s.cx, NV[sel, 2] - s.cz), 90)
        r_in = nr + 0.020
        fall = drop * (1 - 0.35 * (np.abs(t - np.pi) / (np.pi - a_gap))[:, None] ** 4)
        Y = 1.352 + 0.024 * np.sin(np.pi * np.clip(K * 1.7, 0, 1)) - fall * smoothstep((K - 0.2) / 0.8)
        out = np.minimum(s.body_r(A, np.minimum(Y, s.TOP)) + s.off + 0.014, r_in + width)
        r = r_in + (out - r_in) * smoothstep(K * 1.15) + thick * np.sin(np.pi * K)
        P = np.stack([s.cx + r * np.sin(A), Y, s.cz + r * np.cos(A)], -1)
        V, T = sheet(P); J, W_ = transfer_weights(V, SRC_V, SRC_J, SRC_W)
        s.add(name, V, T, mat, J, W_, surf_uv(P, tile))

    # ---- torso surfaces
    def ring(s, t_, y_, off):
        r = s.body_r(t_, y_) + off
        return np.stack([s.cx + r * np.sin(t_), y_ * np.ones_like(t_), s.cz + r * np.cos(t_)], -1)

    def vtop(s, t, y_v, half):
        """neckline height per angle: V opening reaching y_v at the front centre, TOP outside +-half"""
        k = np.clip(np.abs(t) / half, 0, 1)
        return y_v + (s.TOP - y_v) * k ** 1.15

    def shell_v(s, mat, tile, name, y_v, half, extra=0.0, ncol=193, nrow=90, bulge=None):
        t = np.linspace(-np.pi, np.pi, ncol)
        top = s.vtop(t, y_v, half)
        k = np.linspace(0, 1, nrow)
        T_ = np.repeat(t[:, None], nrow, 1); Y = top[:, None] + (s.Y_H - top[:, None]) * k[None]
        o = s.off + extra + (bulge(T_, Y) if bulge else 0)
        s.garment(name, s.ring(T_, Y, o), mat, tile)

    def band(s, name, mat, tile, y0, y1, lift=0.006, puff=0.004, ncol=193, nrow=9):
        t = np.linspace(-np.pi, np.pi, ncol); k = np.linspace(0, 1, nrow)
        T_, K = np.meshgrid(t, k, indexing='ij'); Y = y0 + (y1 - y0) * K
        o = s.off + lift + puff * np.sin(np.pi * K) - 0.004 * ((K == 0) | (K == 1))
        s.garment(name, s.ring(T_, Y, o), mat, tile)

    def strip(s, name, mat, tile, t0, width, y0, y1, lift=0.008, n=80):
        """vertical strip (placket / zip) centred at angle t0"""
        y = np.linspace(y0, y1, n); w = np.linspace(-0.5, 0.5, 7)
        r = s.body_r(np.full(n, t0), y)
        T_ = t0 + w[:, None] * width / r[None]; Y = np.repeat(y[None], 7, 0)
        s.garment(name, s.ring(T_, Y, s.off + lift), mat, tile)

    def disc(s, name, mat, t0, yc, r0, lift, dome=0.004):
        a = np.linspace(0, 2 * np.pi, 21); rr = np.linspace(0.0004, r0, 6)
        R0 = float(s.body_r(np.array([t0]), np.array([yc]))[0])
        T_ = t0 + (rr[None] * np.cos(a)[:, None]) / R0; Y = yc + rr[None] * np.sin(a)[:, None]
        h = lift + dome * np.sqrt(np.clip(1 - (rr / r0) ** 2, 0, 1))[None] - 0.004 * (rr[None] > r0 * 0.99)
        s.garment(name, s.ring(T_, Y, s.off + h), mat, 0.05)

    def collar_lapels(s, mat, tile, y_v, half, w_top, w_mid, name='Lapel', lift=0.008, thick=0.006, notch=True):
        """folded lapel / shawl collar running along the V neckline"""
        for sgn, nm in ((1, 'L'), (-1, 'R')):
            u = np.linspace(0, 1, 44); v = np.linspace(0, 1, 11)
            Y0 = y_v + (s.TOP - y_v) * u
            a_in = half * u ** (1 / 1.15)
            wid = np.interp(u, [0, .1, .45, .72, .755, .80, 1], [0.0, w_mid * .4, w_mid * .85, w_mid, w_mid * (0.55 if notch else 1.0), w_top, w_top * 0.8])
            R0 = s.body_r(a_in * sgn, Y0)
            A = (a_in[:, None] - 0.035 * (u[:, None] < 0.04) + wid[:, None] / R0[:, None] * v[None]) * sgn
            Y = Y0[:, None] + 0.012 * v[None] * u[:, None]
            Y = np.minimum(Y, s.TOP + 0.004)
            o = s.off + lift + thick * np.sin(np.pi * v[None]) ** 0.6 + 0.003 * (1 - v[None]) - 0.006 * (v[None] > 0.99)
            P = np.stack([s.cx + (s.body_r(A, Y) + o) * np.sin(A), Y, s.cz + (s.body_r(A, Y) + o) * np.cos(A)], -1)
            s.garment(f'{name}{nm}', P, mat, tile, flip=sgn < 0)

    def turtleneck(s, mat, tile, name='Turtleneck', y_lo=0.96):
        t = np.linspace(-np.pi, np.pi, 145); y = np.linspace(y_lo, s.TOP - 0.006, 56)
        A, B = np.meshgrid(t, y, indexing='ij'); k = smoothstep((B - 1.318) / 0.026)
        r = (s.body_r(A, B) + 0.0005) * (1 - k) + 0.062 * k
        P = np.stack([s.cx + r * np.sin(A), B, s.cz + r * np.cos(A)], -1)
        V, T = sheet(P); J, W = transfer_weights(V, SRC_V, SRC_J, SRC_W)
        s.add(name, V, T, mat, J, W, surf_uv(P, tile))
        NV = s.nk['POSITION']; sel = (NV[:, 1] > 1.34) & (NV[:, 1] < 1.40)
        nc = NV[sel].mean(0); nr = np.percentile(np.hypot(NV[sel, 0] - nc[0], NV[sel, 2] - nc[2]), 90)
        v = np.linspace(0, 1, 24)
        yn = 1.328 + 0.072 * np.minimum(v * 1.55, 1) - 0.038 * smoothstep((v - 0.645) / 0.355)
        rn = nr + 0.006 + 0.012 * smoothstep((v - 0.52) / 0.22)
        A, I = np.meshgrid(t, np.arange(24), indexing='ij')
        P = np.stack([nc[0] + rn[I] * np.sin(A), yn[I], nc[2] + rn[I] * np.cos(A)], -1)
        s.on_neck(name + 'Roll', P, mat, tile)

    # ---- legs
    def trousers(s, mat, tile, grow=0.0):
        p = PR['trousers']; V = p['POSITION'].copy(); T = p['idx'].reshape(-1, 3); ch = s.ch
        N = normals(V, T); V = V + N * grow
        ang = np.zeros(len(V)); cx = s.cx
        for sd in ('Left', 'Right'):
            hp, kn, ft = ch.bp(sd + 'UpLeg'), ch.bp(sd + 'Leg'), ch.bp(sd + 'Foot'); sel = (V[:, 0] - cx) * (hp[0] - cx) > 0
            axz = np.stack([np.interp(V[sel, 1], [ft[1], kn[1], hp[1]], [ft[q], kn[q], hp[q]]) for q in (0, 2)], 1)
            rel = V[sel][:, [0, 2]] - axz; ang[sel] = np.arctan2(rel[:, 0], rel[:, 1]) / (2 * np.pi)
        k = max(1, round(2 * np.pi * 0.065 / tile))
        idx = list(range(len(V))); U = list(ang * k); T2 = T.copy(); dup = {}
        for f in range(len(T2)):
            a = ang[T2[f]]
            if a.max() - a.min() > 0.5:
                for q in range(3):
                    vi = T2[f, q]
                    if ang[vi] < 0:
                        if vi not in dup: dup[vi] = len(idx); idx.append(vi); U.append((ang[vi] + 1) * k)
                        T2[f, q] = dup[vi]
        idx = np.array(idx)
        s.add('Trousers', V[idx], T2, mat, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], np.stack([np.array(U), V[idx, 1] / tile], 1))

    # ---- head
    def head(s):
        if not hasattr(s, '_head'):
            V, T = mesh_tris(G, 'Face', {'skin_vc'}); HV, HT = mesh_tris(G, 'Hair', {'hair_white'})
            V2 = np.concatenate([V, HV]); T2 = np.concatenate([T, HT + len(V)])
            cen = np.array([V[:, 0].mean(), 0, (V[:, 2].min() + V[:, 2].max()) / 2])
            tt = np.linspace(-np.pi, np.pi, 145); ys = np.linspace(1.56, V[:, 1].max() - 0.004, 56)
            HR = ray_radii(V2, T2, cen[0], cen[2], tt[:-1], ys); HR = fill_smooth(HR, 1.5, 0.8); HR = np.r_[HR, HR[:1]]
            def head_r(t_, y_):
                t_, y_ = np.broadcast_arrays(t_, y_)
                fc = np.mod(t_ + np.pi, 2 * np.pi) / (2 * np.pi) * 144; fr = np.interp(y_, ys, np.arange(len(ys)))
                return map_coordinates(HR, [fc, fr], order=1, mode='nearest')
            s._head = (head_r, cen, V[:, 1].max())
        return s._head

    def rigid_add(s, name, V, T, mat, UV, bone='Head', N=None):
        J, W = s.ch.rigid(len(V), bone); s.add(name, V, T, mat, J, W, UV, N=N)

    def fuzz(s, name, V, T, mat, bone, count, length, width, seed, J=None, W=None):
        """short fibre blades scattered over a surface"""
        rng = np.random.default_rng(seed); Nn = normals(V, T); pick = rng.choice(len(V), count)
        base = V[pick]; nn = Nn[pick] + rng.standard_normal((count, 3)) * 0.35; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        tv = np.cross(nn, rng.standard_normal(nn.shape)); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9
        L = rng.uniform(*length, (count, 1)); tip = base + nn * L
        HV = np.stack([base - tv * width, base + tv * width, tip], 1).reshape(-1, 3)
        HT = np.arange(len(HV)).reshape(-1, 3); HT = np.concatenate([HT, HT[:, ::-1]])
        HU = np.tile(np.array([[0, 0], [0.04, 0], [0.02, 0.15]]), (count, 1)) + np.repeat(rng.random((count, 2)), 3, 0)
        if J is None: J2, W2 = s.ch.rigid(len(HV), bone)
        else: J2, W2 = np.repeat(J[pick], 3, 0), np.repeat(W[pick], 3, 0)
        s.add(name, HV, HT, mat, J2, W2, HU, N=np.repeat(Nn[pick], 3, 0))

    # ---- spring-bone chains
    def chain(s, name, parent, pts, stiff, damp, grav, front=None):
        s.chains.append(dict(name=f'{s.outfit}_{name}', parent=parent, pts=np.asarray(pts, float), stiff=stiff, damp=damp, grav=grav, front=front))
        return len(s.chains) - 1

    def chain_part(s, ci, name, V, T, mat, UV, u, N=None, rigid_all=False):
        """u in [0,1] per vertex = position along chain; weights blend neighbouring chain bones (parent bone at the very top)"""
        ch = s.ch; c = s.chains[ci]; n = len(c['pts']) - 1
        J = np.zeros((len(V), 4), np.int64); W = np.zeros((len(V), 4))
        J[:, 0] = s.jid(c['parent']); W[:, 0] = 1
        s.out.append(dict(name=name, V=np.asarray(V, float), T=np.asarray(T, np.int64), mat=mat, J=J, W=W, UV=UV, seated=None, N=N,
                          chain=(ci, np.clip(u, 0, 1) * n, rigid_all)))
