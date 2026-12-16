"""Procedural mesh helpers."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates

def grid_tris(C, R, wrap, flip=False):
    t = []
    for c in range(C if wrap else C - 1):
        c1 = (c + 1) % C
        for r in range(R - 1):
            a, b, d, e = c * R + r, c1 * R + r, c * R + r + 1, c1 * R + r + 1
            t += [(a, d, b), (b, d, e)]
    t = np.array(t)
    return t[:, ::-1].copy() if flip else t

def normals(V, T, weld=True):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], fn)
    if weld:
        key = np.round(V * 2e4).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
        S = np.zeros((inv.max() + 1, 3)); np.add.at(S, inv, N); N = S[inv]
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

def orient_outward(V, T, inside_point_fn):
    """flip triangles so that face normals point away from inside_point_fn(centroids)"""
    c = V[T].mean(1); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    s = np.sum(fn * (c - inside_point_fn(c)), 1).sum()
    return T if s > 0 else T[:, ::-1].copy()

def closed_grid_with_seam(Pg, wrap=True):
    """Pg (C,R,3) -> verts/tris/param with a duplicated seam column so UVs don't wrap. returns V, T, (col_index,row_index)"""
    C, R, _ = Pg.shape
    if wrap:
        cols = np.r_[np.arange(C), 0]
    else:
        cols = np.arange(C)
    V = Pg[cols].reshape(-1, 3)
    T = grid_tris(len(cols), R, False)
    return V, T, cols

def grid_uv(Pg, cols, tile):
    """UV in tiles from arc lengths of grid Pg (C,R,3)"""
    Q = Pg[cols]
    du = np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1); u = np.r_[0, np.cumsum(du)]
    dv = np.linalg.norm(np.diff(Q, axis=1), axis=2).mean(0); v = np.r_[0, np.cumsum(dv)]
    tot = u[-1]; k = max(1, round(tot / tile)); u = u / tot * k
    U, Vv = np.meshgrid(u, v / tile, indexing='ij')
    return np.stack([U, Vv], -1).reshape(-1, 2)

def transfer_weights(V, srcV, srcJ, srcW, k=6):
    tree = cKDTree(srcV); d, i = tree.query(V, k=k)
    wd = 1.0 / (d + 0.004) ** 2; wd /= wd.sum(1, keepdims=True)
    n = len(V); nj = int(srcJ.max()) + 1
    acc = np.zeros((n, nj))
    for kk in range(k):
        for s in range(4):
            np.add.at(acc, (np.arange(n), srcJ[i[:, kk], s]), wd[:, kk] * srcW[i[:, kk], s])
    top = np.argsort(-acc, axis=1)[:, :4]
    W = np.take_along_axis(acc, top, 1); W /= W.sum(1, keepdims=True)
    return top, W

def smoothstep(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def sweep(path, frames_n, frames_b, ra, rb, sides=16, power=2.0):
    """tube along path (K,3) with cross-section frame vectors n,b (K,3) and radii ra,rb (K,). returns grid (K,sides,3)"""
    th = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    e = 2.0 / power
    cc = np.sign(c) * np.abs(c) ** e; ss = np.sign(s) * np.abs(s) ** e
    return path[:, None] + frames_n[:, None] * (ra[:, None] * cc[None])[..., None] + frames_b[:, None] * (rb[:, None] * ss[None])[..., None]

def path_frames(path, up):
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.cross(np.broadcast_to(up, t.shape), t); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    b = np.cross(t, n); return t, n, b

def ray_radii(V, T, cx, cz, th, ys):
    """max horizontal hit distance of rays from the (cx,y,cz) axis against mesh (V,T). returns (len(th),len(ys)), nan if no hit"""
    A = V[T[:, 0]]; E1 = V[T[:, 1]] - A; E2 = V[T[:, 2]] - A
    lo = np.minimum(np.minimum(A[:, 1], A[:, 1] + E1[:, 1]), A[:, 1] + E2[:, 1]); hi = np.maximum(np.maximum(A[:, 1], A[:, 1] + E1[:, 1]), A[:, 1] + E2[:, 1])
    out = np.full((len(th), len(ys)), np.nan)
    D = np.stack([np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    for iy, y in enumerate(ys):
        sel = (lo <= y) & (hi >= y)
        if not sel.any(): continue
        a, e1, e2 = A[sel], E1[sel], E2[sel]
        h = np.cross(D[:, None], e2[None]); det = np.sum(e1[None] * h, -1)
        ok = np.abs(det) > 1e-14; f = np.where(ok, 1 / np.where(ok, det, 1), 0)
        sv = np.array([cx, y, cz]) - a
        u = f * np.sum(sv[None] * h, -1); q = np.cross(sv, e1)
        v = f * np.sum(D[:, None] * q[None], -1); t = f * np.sum(e2 * q, -1)[None]
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
        tt = np.where(hit, t, -1).max(1); out[tt > 0, iy] = tt[tt > 0]
    return out

def fill_smooth(R, sig_t=2.0, sig_y=1.5):
    from scipy.ndimage import gaussian_filter1d
    R = R.copy()
    for k in range(R.shape[1]):
        c = R[:, k]; bad = np.isnan(c)
        if bad.all(): continue
        if bad.any():
            i = np.arange(len(c)); c[bad] = np.interp(i[bad], i[~bad], c[~bad], period=len(c))
        R[:, k] = c
    for k in range(R.shape[1]):
        if np.isnan(R[:, k]).any():
            good = np.where(~np.isnan(R[0]))[0]; R[:, k] = R[:, good[np.abs(good - k).argmin()]]
    R = gaussian_filter1d(R, sig_t, axis=0, mode='wrap'); return gaussian_filter1d(R, sig_y, axis=1, mode='nearest')

def surf_uv(S, tile):
    """per-vertex arc-length UV of a grid (C,R,3); u centred on the middle column"""
    du = np.linalg.norm(np.diff(S, axis=0), axis=2); u = np.r_[np.zeros((1, S.shape[1])), np.cumsum(du, 0)]
    u = u - u[S.shape[0] // 2][None]
    dv = np.linalg.norm(np.diff(S, axis=1), axis=2); v = np.c_[np.zeros((S.shape[0], 1)), np.cumsum(dv, 1)]
    return np.stack([u, v], -1).reshape(-1, 2) / tile

def sheet(P, T_flip=False):
    """grid (C,R,3), open -> V,T"""
    C, R, _ = P.shape
    return P.reshape(-1, 3), grid_tris(C, R, False, T_flip)

def merge(items):
    """[(V,T,UV)] -> V,T,UV"""
    Vs, Ts, Us = [], [], []; o = 0
    for V, T, U in items:
        Vs.append(V); Ts.append(T + o); Us.append(U if U is not None else np.zeros((len(V), 2))); o += len(V)
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Us)

def torus_link(center, ex, ey, ez, a, b, r, n=48, m=10, power=3.0):
    ph = np.linspace(0, 2 * np.pi, n + 1); e = 2 / power
    c, s = np.cos(ph), np.sin(ph)
    px = a * np.sign(c) * np.abs(c) ** e; py = b * np.sign(s) * np.abs(s) ** e
    path = center + px[:, None] * ex + py[:, None] * ey
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    nn = np.cross(t, ez); nn /= np.linalg.norm(nn, axis=1, keepdims=True); bb = np.cross(t, nn)
    q = np.linspace(0, 2 * np.pi, m + 1)
    P = path[:, None] + r * (np.cos(q)[None, :, None] * nn[:, None] + np.sin(q)[None, :, None] * bb[:, None])
    V, T = sheet(P); return V, T, surf_uv(P, 0.05)

def arm_uv(ch, V, T, tile):
    """cylindrical UV around the Arm->ForeArm->Hand polyline; splits wrap-around triangles. returns V_index, T, UV"""
    cx = ch.bp('Hips')[0]
    uv = np.zeros((len(V), 2)); ang = np.zeros(len(V))
    for sd in ('Left', 'Right'):
        pts = [ch.bp(sd + 'Arm'), ch.bp(sd + 'ForeArm'), ch.bp(sd + 'Hand')]
        sel = (V[:, 0] - cx) * (pts[0][0] - cx) > 0
        ax = pts[2] - pts[0]; L = np.linalg.norm(ax); ax /= L
        rel = V[sel] - pts[0]; along = rel @ ax
        e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        ang[sel] = np.arctan2(rel @ e1, rel @ e2) / (2 * np.pi)
        uv[sel, 1] = along / tile
    k = max(1, round(2 * np.pi * 0.045 / tile))
    idx = list(range(len(V))); U = list(ang * k); T2 = T.copy(); dup = {}
    for f in range(len(T2)):
        a = ang[T2[f]]
        if a.max() - a.min() > 0.5:
            for q in range(3):
                vi = T2[f, q]
                if ang[vi] < 0:
                    if vi not in dup:
                        dup[vi] = len(idx); idx.append(vi); U.append((ang[vi] + 1) * k)
                    T2[f, q] = dup[vi]
    idx = np.array(idx)
    return idx, T2, np.stack([np.array(U), uv[idx, 1]], 1)
