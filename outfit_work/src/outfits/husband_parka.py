"""Husband: mustard fur-hood parka, grey turtleneck, grey tweed flat cap, ivory trousers, gold curled-toe khussa."""
from build import *
from geo import *
from seated import Drape
from scipy.ndimage import gaussian_filter1d, gaussian_filter
WHO, OUT = 'husband', 'parka'
NYLON = dict(name='parka_mustard', tex='nylon_yellow_color.png', normal='nylon_yellow_normal.png', double=True, rough=0.72)
FUR = dict(name='parka_fur', tex='fur_color.png', double=True, rough=1.0)
ZIP = dict(name='parka_zip', color=(0.022, 0.050, 0.036), rough=0.5, double=True)
SNAP = dict(name='parka_snap', color=(0.55, 0.52, 0.46), rough=0.4, metal=0.15, double=True)
HAIRS = dict(name='parka_fur_hairs', color=(0.60, 0.50, 0.36), rough=1.0)
KNIT = dict(name='parka_turtleneck', tex='knit_color.png', normal='knit_normal.png', double=True, rough=0.98)
TWEED = dict(name='parka_cap_tweed', tex='tweed_color.png', color=(0.62, 0.62, 0.62), double=True, rough=0.97)
IVORY = dict(name='parka_trousers', tex='ivory_cotton_color.png', normal='ivory_cotton_normal.png', double=True, rough=0.93)
BROC = dict(name='khussa_brocade', tex='brocade_color.png', normal='brocade_normal.png', mr='brocade_mr.png', rough=1.0, metal=0.55, double=True)
LINING = dict(name='khussa_lining', color=(0.14, 0.012, 0.014), rough=0.85, double=True)
SOLE = dict(name='khussa_sole', color=(0.16, 0.065, 0.028), rough=0.85, double=True)

def parts():
    ch = Ch(WHO); out = []
    hip = ch.bp('Hips'); cx, cz = hip[0], hip[2]
    SKIN = ch.prims['skin']['mat']
    def add(name, V, T, mat, J, W, UV, seated=None, color=None):
        p = part(WHO, OUT, name, V, T, mat, J, W, UV, seated); p['color'] = color; out.append(p)
    mats = ('coat_vc', 'shirt', 'lapel'); o = 0; VV = []; TT = []
    for m in mats:
        p = ch.prims[m]; VV.append(p['POSITION']); TT.append(p['idx'].reshape(-1, 3) + o); o += len(p['POSITION'])
    CV, CT = np.concatenate(VV), np.concatenate(TT)
    TOP = 1.352
    th = np.linspace(-np.pi, np.pi, 145); ys = np.linspace(0.67, TOP, 76)
    RR = ray_radii(CV, CT, cx, cz, th[:-1], ys); RR = fill_smooth(RR, 3.0, 1.6); RR = np.r_[RR, RR[:1]]
    def body_r(t_, y_):
        t_, y_ = np.broadcast_arrays(t_, y_)
        t_ = np.mod(t_ + np.pi, 2 * np.pi) - np.pi
        fc = (t_ + np.pi) / (2 * np.pi) * 144; fr = np.interp(y_, ys, np.arange(len(ys)))
        return map_coordinates(RR, [fc, fr], order=1, mode='nearest')
    def on_body(t_, y_, off):
        r = body_r(t_, y_) + off
        return np.stack([cx + r * np.sin(t_), y_, cz + r * np.cos(t_)], -1)
    src = ch.prims['coat_vc']
    Y_W, Y_H = 0.945, 0.690
    def puff(y): return 0.014 + 0.005 * np.sin((y - 0.70) * 2 * np.pi / 0.115) ** 2
    def prof(t_, y):
        base = body_r(t_, np.maximum(y, 0.675))
        return base + puff(y)
    D = Drape(ch, prof, Y_W, Y_H, C=176, R=44, fold_n=9, fold_amp=0.012, relax=15, margin=0.020, smooth=4.5)
    def garment(name, P, mat, tile, off=None, drape=True):
        V, T = sheet(P); J, W = transfer_weights(V, src['POSITION'], src['JOINTS_0'], src['WEIGHTS_0'])
        low = V[:, 1] < 1.0
        if low.any():
            k = smoothstep((1.0 - V[low, 1]) / 0.055)
            Jl, Wl = J[low], W[low]; hard = k > 0.999
            Jh, Wh = ch.rigid(hard.sum(), 'Hips' if drape else 'Spine'); Jl[hard], Wl[hard] = Jh, Wh; J[low], W[low] = Jl, Wl
        S = D.seated(V, J, W, offset=off, ramp=0.045) if drape and (V[:, 1] < Y_W).any() else None
        uvsrc = S.reshape(P.shape) if S is not None else P
        add(name, V, T, mat, J, W, surf_uv(uvsrc, tile), S)
    def opening(y): return np.interp(y, [Y_H, 1.0, 1.22, TOP], [0.40, 0.31, 0.29, 0.50])
    # ---------- parka shell, open at the front ----------
    yv = np.linspace(TOP, Y_H, 96); k = np.linspace(0, 1, 169)
    op = opening(yv)[None]; TH = op + k[:, None] * (2 * np.pi - 2 * op); YG = np.repeat(yv[None], 169, 0)
    r = prof(TH, YG)
    P = np.stack([cx + r * np.sin(TH), YG, cz + r * np.cos(TH)], -1)
    garment('Parka_Shell', P, NYLON, 0.22)
    # hem band + zipper tapes along both front edges
    for sgn, nm in ((1, 'L'), (-1, 'R')):
        yv2 = np.linspace(TOP - 0.03, Y_H, 90); w = np.linspace(0, 1, 6)
        TH2 = sgn * (opening(yv2)[None] + (w[:, None] * 0.016 - 0.002) / prof(opening(yv2), yv2)[None]); YG2 = np.repeat(yv2[None], 6, 0)
        r2 = prof(TH2, YG2) + 0.004
        garment(f'Parka_Zip{nm}', np.stack([cx + r2 * np.sin(TH2), YG2, cz + r2 * np.cos(TH2)], -1), ZIP, 0.05)
    # pocket flaps + snaps
    for sgn, nm in ((1, 'L'), (-1, 'R')):
        t_ = np.linspace(0.52, 1.20, 30) * sgn; yv2 = np.linspace(0.845, 0.790, 12)
        A2, B2 = np.meshgrid(t_, yv2, indexing='ij'); r2 = prof(A2, B2) + 0.007
        garment(f'Parka_Pocket{nm}', np.stack([cx + r2 * np.sin(A2), B2, cz + r2 * np.cos(A2)], -1), NYLON, 0.22)
        for q, tt in enumerate((0.64, 1.08)):
            a_ = np.linspace(0, 2 * np.pi, 17); rr_ = np.linspace(0.0005, 0.008, 4)
            tc = sgn * tt; yc = 0.803
            TH3 = tc + (rr_[None] * np.cos(a_)[:, None]) / 0.24; YG3 = yc + rr_[None] * np.sin(a_)[:, None]
            r3 = prof(TH3, YG3) + 0.011
            garment(f'Parka_Snap{nm}{q}', np.stack([cx + r3 * np.sin(TH3), YG3, cz + r3 * np.cos(TH3)], -1), SNAP, 0.05)
    # ---------- sleeves + cuffs ----------
    p = ch.prims['sleeve']; Vs = p['POSITION'].copy(); Ts = p['idx'].reshape(-1, 3); N = normals(Vs, Ts)
    for sd in ('Left', 'Right'):
        a, b = ch.bp(sd + 'Arm'), ch.bp(sd + 'Hand'); ax = (b - a) / np.linalg.norm(b - a)
        sel = (Vs[:, 0] - cx) * (a[0] - cx) > 0; al = (Vs - a) @ ax
        Vs[sel] += N[sel] * (0.011 + 0.006 * np.sin(al[sel] * 2 * np.pi / 0.115) ** 2)[:, None]
    idx, T2, UV = arm_uv(ch, Vs, Ts, 0.14)
    add('Parka_Sleeves', Vs[idx], T2, NYLON, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], UV)
    p = ch.prims['cuff']; Vc = p['POSITION'].copy(); Tc = p['idx'].reshape(-1, 3); Vc = Vc + normals(Vc, Tc) * 0.009
    idx, T2, UV = arm_uv(ch, Vc, Tc, 0.14)
    add('Parka_Cuffs', Vc[idx], T2, NYLON, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], UV)
    # ---------- fur ruff + folded hood ----------
    def tube_on(path, ra, rb, sides, noise, seed):
        t, n, b = path_frames(path, np.array([0, 1.0, 0]))
        G = sweep(path, n, b, ra, rb, sides)
        rng = np.random.default_rng(seed); z = rng.standard_normal(G.shape[:2])
        z = gaussian_filter(z, (0.8, 0.8), mode=('nearest', 'wrap')); z /= np.abs(z).max()
        d = G - path[:, None]; G = G + d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9) * (noise * (0.55 + z))[..., None]
        G = np.concatenate([G, G[:, :1]], 1); return G
    u = np.linspace(0, 1, 120)
    ang = 0.50 + u * (2 * np.pi - 1.0)
    yk = np.interp(np.abs(ang - np.pi), [0, 1.2, 1.9, 2.35, np.pi], [1.392, 1.372, 1.335, 1.285, 1.235])
    rk = body_r(ang, np.minimum(yk, 1.30)) + 0.030
    rk = np.where(np.abs(ang - np.pi) < 1.4, np.maximum(rk, 0.125), rk)
    path = np.stack([cx + rk * np.sin(ang), yk, cz + rk * np.cos(ang)], 1)
    path = gaussian_filter1d(path, 3, axis=0, mode='nearest')
    taper = np.sin(np.pi * np.clip(u, 0.01, 0.99)) ** 0.35
    G = tube_on(path, 0.044 * taper, 0.040 * taper, 26, 0.013, 3)
    V, T = sheet(G); J, W = transfer_weights(V, src['POSITION'], src['JOINTS_0'], src['WEIGHTS_0'])
    add('Parka_FurRuff', V, T, FUR, J, W, surf_uv(G, 0.10))
    # guard hairs: short tapered blades for a soft silhouette
    rng = np.random.default_rng(5); Nn = normals(V, T); pick = rng.choice(len(V), 5200)
    base_ = V[pick]; nn = Nn[pick]; ctr = path[np.minimum(pick // G.shape[1], len(path) - 1)]
    nn = base_ - ctr; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    tv = np.cross(nn, rng.standard_normal(nn.shape)); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9
    L = rng.uniform(0.009, 0.019, (len(pick), 1)); tip = base_ + nn * L + rng.standard_normal(nn.shape) * 0.006 - np.array([0, 0.008, 0])
    HV = np.stack([base_ - tv * 0.0032, base_ + tv * 0.0032, tip], 1).reshape(-1, 3)
    HT = np.arange(len(HV)).reshape(-1, 3); HT = np.concatenate([HT, HT[:, ::-1]])
    HU = np.tile(np.array([[0, 0], [0.06, 0], [0.03, 0.3]]), (len(pick), 1)) + np.repeat(rng.random((len(pick), 2)), 3, 0)
    HN = np.repeat(nn, 3, 0)
    add('Parka_FurHairs', HV, HT, HAIRS, np.repeat(J[pick], 3, 0), np.repeat(W[pick], 3, 0), HU); out[-1]['N'] = HN
    a_ = np.linspace(np.pi - 1.25, np.pi + 1.25, 70); v = np.linspace(0, 1, 34)
    A2, V2 = np.meshgrid(a_, v, indexing='ij'); env = np.cos((A2 - np.pi) / 1.25 * np.pi / 2) ** 0.6
    YG2 = 1.352 - V2 * (0.20 * (0.45 + 0.55 * env))
    bulge = 0.018 + 0.052 * env * np.sin(np.pi * np.clip(V2, 0, 1) ** 0.75) + 0.006 * np.sin(V2 * 14 + A2 * 3) * env
    Ph = on_body(A2, YG2, 0.0); dirv = np.stack([np.sin(A2), np.zeros_like(A2), np.cos(A2)], -1)
    garment('Parka_Hood', Ph + dirv * (bulge + 0.014)[..., None], NYLON, 0.22, drape=False)
    # ---------- turtleneck ----------
    t_ = np.linspace(-np.pi, np.pi, 145); yv2 = np.linspace(0.975, TOP - 0.008, 56)
    A2, B2 = np.meshgrid(t_, yv2, indexing='ij'); k2 = smoothstep((B2 - 1.318) / 0.026)
    r2 = (body_r(A2, B2) + 0.001) * (1 - k2) + 0.062 * k2
    garment('Parka_Turtleneck', np.stack([cx + r2 * np.sin(A2), B2, cz + r2 * np.cos(A2)], -1), KNIT, 0.13, drape=False)
    nk = ch.prims['skin_vc']; NV = nk['POSITION']
    nc = NV[(NV[:, 1] > 1.34) & (NV[:, 1] < 1.40)].mean(0); nr = np.percentile(np.hypot(NV[:, 0] - nc[0], NV[:, 2] - nc[2])[(NV[:, 1] > 1.34) & (NV[:, 1] < 1.40)], 90)
    v = np.linspace(0, 1, 22); yn = 1.330 + 0.068 * np.minimum(v * 1.6, 1) - 0.040 * smoothstep((v - 0.625) / 0.375)
    rn = nr + 0.008 + 0.011 * smoothstep((v - 0.5) / 0.25)
    A2, I2 = np.meshgrid(t_, np.arange(22), indexing='ij')
    Pn = np.stack([nc[0] + rn[I2] * np.sin(A2), yn[I2], nc[2] + rn[I2] * np.cos(A2)], -1)
    V, T = sheet(Pn); J, W = transfer_weights(V, NV, nk['JOINTS_0'], nk['WEIGHTS_0'])
    add('Parka_TurtleNeckRoll', V, T, KNIT, J, W, surf_uv(Pn, 0.13))
    # ---------- ivory trousers ----------
    p = ch.prims['trousers']; Vt = p['POSITION'].copy(); Tt = p['idx'].reshape(-1, 3)
    keep = (Vt[Tt][:, :, 1] < 1.02).all(1); Tk = Tt[keep]; used, inv = np.unique(Tk, return_inverse=True)
    Vk = Vt[used]; Tk = inv.reshape(-1, 3); uvk = np.zeros((len(Vk), 2)); angk = np.zeros(len(Vk))
    for sd in ('Left', 'Right'):
        hp, kn, ft = ch.bp(sd + 'UpLeg'), ch.bp(sd + 'Leg'), ch.bp(sd + 'Foot'); sel = (Vk[:, 0] - cx) * (hp[0] - cx) > 0
        axz = np.stack([np.interp(Vk[sel, 1], [ft[1], kn[1], hp[1]], [ft[q] , kn[q], hp[q]]) for q in (0, 2)], 1)
        rel = Vk[sel][:, [0, 2]] - axz; grow = np.interp(Vk[sel, 1], [0.06, 0.2, 0.5, 0.75], [0.05, 0.10, 0.06, 0.0])
        nv = Vk[sel]; nv[:, [0, 2]] = axz + rel * (1 + grow)[:, None]; Vk[sel] = nv
        angk[sel] = np.arctan2(rel[:, 0], rel[:, 1]) / (2 * np.pi)
    idx = list(range(len(Vk))); U = list(angk * 3); Tk2 = Tk.copy(); dup = {}
    for f in range(len(Tk2)):
        a = angk[Tk2[f]]
        if a.max() - a.min() > 0.5:
            for q in range(3):
                vi = Tk2[f, q]
                if angk[vi] < 0:
                    if vi not in dup: dup[vi] = len(idx); idx.append(vi); U.append((angk[vi] + 1) * 3)
                    Tk2[f, q] = dup[vi]
    idx = np.array(idx)
    add('Parka_Trousers', Vk[idx], Tk2, IVORY, p['JOINTS_0'][used][idx], p['WEIGHTS_0'][used][idx], np.stack([np.array(U), Vk[idx, 1] / 0.16], 1))
    # ---------- khussa + bare feet ----------
    for sd in ('Left', 'Right'):
        f, tb, te = ch.bp(sd + 'Foot'), ch.bp(sd + 'ToeBase'), ch.bp(sd + 'Toe_End')
        d = te - f; d[1] = 0; d /= np.linalg.norm(d); lat = np.array([d[2], 0, -d[0]]); UP = np.array([0, 1.0, 0])
        heel = np.array([f[0], 0, f[2]]) - d * 0.066; L = 0.272; nu, npz = 130, 64
        u = np.linspace(0, 1, nu)
        wid = np.interp(u, [0, .06, .2, .45, .68, .84, .94, 1], [.022, .036, .041, .042, .047, .040, .024, .010])
        ht = np.interp(u, [0, .08, .25, .5, .7, .86, .95, 1], [.058, .066, .066, .060, .055, .045, .032, .016])
        sole = np.full(nu, 0.009)
        ph = np.linspace(0, np.pi, npz); c_, s_ = np.cos(ph), np.sin(ph)
        X = wid[:, None] * np.sign(c_)[None] * np.abs(c_)[None] ** 0.8
        Yp = sole[:, None] + ht[:, None] * s_[None] ** 0.8
        P = heel + (u * L)[:, None, None] * d + X[..., None] * lat + Yp[..., None] * UP
        V, T = sheet(P)
        uu = np.repeat(u[:, None], npz, 1); hh = np.repeat(s_[None] ** 0.8, nu, 0)
        f_ = ((uu - 0.34) / 0.285) ** 2 + ((hh - 1.0) / 0.55) ** 2
        Tu = T[~(f_.reshape(-1)[T] < 1).any(1)]
        us, inv = np.unique(Tu, return_inverse=True); uvU = surf_uv(P, 0.12)[us]; VU = V[us]; TU = inv.reshape(-1, 3)
        # curled toe
        sc = np.linspace(0, 1, 60); base_ = heel + d * (0.93 * L) + UP * 0.028
        angc = sc ** 0.9 * 3.55; radc = 0.052 * (1 - 0.50 * sc)
        step = (np.cos(angc)[:, None] * d + np.sin(angc)[:, None] * UP) * (radc * 3.55 / 60)[:, None]
        pathc = base_ + np.cumsum(step, 0)
        tg = np.gradient(pathc, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        nb = np.cross(np.broadcast_to(lat, tg.shape), tg)
        Gc = sweep(pathc, np.broadcast_to(lat, tg.shape), nb, np.interp(sc, [0, .35, 1], [.024, .010, .0022]), np.interp(sc, [0, .35, 1], [.020, .009, .0022]), 18)
        Gc = np.concatenate([Gc, Gc[:, :1]], 1); Vc_, Tc_ = sheet(Gc)
        xs = np.linspace(-1, 1, 9)
        Sb = heel + (u * L)[:, None, None] * d + (wid[:, None] * xs[None])[..., None] * lat + (sole[:, None] + 0 * xs[None])[..., None] * UP
        V1, T1 = sheet(Sb)
        Vk_, Tk_, UVk = merge([(VU, TU, uvU), (Vc_, Tc_, surf_uv(Gc, 0.12))])
        J, W = ch.rigid(len(Vk_), sd + 'Foot'); add(f'Khussa_{sd}', Vk_, Tk_, BROC, J, W, UVk)
        Pl = heel + (u * L)[:, None, None] * d + (X * 0.955)[..., None] * lat + (sole[:, None] + 0.001 + (ht - 0.003)[:, None] * s_[None] ** 0.8)[..., None] * UP
        Vl, Tl = sheet(Pl); Tl = Tl[~(f_.reshape(-1)[Tl] < 1).any(1)]; ul, inv = np.unique(Tl, return_inverse=True)
        J, W = ch.rigid(len(ul), sd + 'Foot'); add(f'Khussa_Lining{sd}', Vl[ul], inv.reshape(-1, 3), LINING, J, W, None)
        lo_ = Sb.copy(); lo_[..., 1] = 0.0; wall = np.stack([Sb[:, 0], lo_[:, 0]], 1); wall2 = np.stack([Sb[:, -1], lo_[:, -1]], 1)
        V2, T2_ = sheet(lo_); V3, T3 = sheet(wall); V4, T4 = sheet(wall2)
        Vs_, Ts_, _ = merge([(V1, T1, None), (V2, T2_, None), (V3, T3, None), (V4, T4, None)])
        J, W = ch.rigid(len(Vs_), sd + 'Foot'); add(f'Khussa_Sole{sd}', Vs_, Ts_, SOLE, J, W, None)
        uf = np.linspace(0.04, 0.88, 44); wf = np.interp(uf, u, wid) - 0.006; hf = np.interp(uf, u, ht) - 0.008; sf = np.interp(uf, u, sole) + 0.003
        endk = np.minimum(1, np.minimum(uf - 0.03, 0.89 - uf) / 0.06) ** 0.5; wf *= endk
        ph2 = np.linspace(0, 2 * np.pi, 33)
        Pf = heel + (uf * L)[:, None, None] * d + (wf[:, None] * np.cos(ph2)[None])[..., None] * lat + (sf[:, None] + (hf / 2)[:, None] * (1 + np.sin(ph2))[None])[..., None] * UP
        av = np.linspace(0, 1, 16); ra = 0.031 + 0.004 * av
        Pa = np.array([f[0], 0, f[2]]) + (ra[:, None] * np.cos(ph2)[None])[..., None] * lat + (ra[:, None] * np.sin(ph2)[None])[..., None] * d + (0.030 + 0.13 * av)[:, None, None] * UP
        V1, T1 = sheet(Pf); V2, T2_ = sheet(Pa); Vf, Tf, _ = merge([(V1, T1, None), (V2, T2_, None)])
        J, W = ch.rigid(len(Vf), sd + 'Foot'); add(f'Khussa_Foot{sd}', Vf, Tf, SKIN, J, W, None, color=np.ones((len(Vf), 3)))
    # ---------- hands (bare) ----------
    add_hands = ch.prims['skin']
    # ---------- flat cap ----------
    face = {p_['matname']: p_ for p_ in read_prims(g, ch.face_node)}; hair = {p_['matname']: p_ for p_ in read_prims(g, ch.hair_node)}
    o = 0; VV = []; TT = []
    for pr in (face['skin_vc'],):
        VV.append(pr['POSITION']); TT.append(pr['idx'].reshape(-1, 3) + o); o += len(pr['POSITION'])
    HVv, HTt = np.concatenate(VV), np.concatenate(TT)
    hb = ch.bp('Head'); top_y = HVv[:, 1].max()
    cen = np.array([HVv[:, 0].mean(), 0, (HVv[:, 2].min() + HVv[:, 2].max()) / 2])
    tt_ = np.linspace(-np.pi, np.pi, 145)
    ysh = np.linspace(1.59, top_y - 0.004, 40)
    HR = ray_radii(HVv, HTt, cen[0], cen[2], tt_[:-1], ysh); HR = fill_smooth(HR, 2.5, 1.0); HR = np.r_[HR, HR[:1]]
    def head_r(t_, y_):
        t_, y_ = np.broadcast_arrays(t_, y_)
        fc = (np.mod(t_ + np.pi, 2 * np.pi)) / (2 * np.pi) * 144; fr = np.interp(y_, ysh, np.arange(len(ysh)))
        return map_coordinates(HR, [fc, fr], order=1, mode='nearest')
    v = np.linspace(0, 1, 46); A2, V2 = np.meshgrid(tt_, v, indexing='ij')
    front = 0.5 + 0.5 * np.cos(A2)
    def band(a_): f_ = 0.5 + 0.5 * np.cos(a_); return 1.588 + 0.052 * smoothstep(f_)
    y_band = band(A2); crown = top_y + 0.008
    phi = V2 * np.pi / 2
    Yc = y_band + (crown - y_band) * np.sin(phi) ** 0.72
    Yc -= 0.022 * front ** 2 * np.sin(phi) ** 2 * (1 - 0.3 * V2)            # crown slopes down towards the peak
    r_head = head_r(A2, np.minimum(Yc, top_y - 0.006))
    rc = r_head + 0.011 + (0.018 + 0.030 * front) * np.sin(np.pi * np.clip(V2 * 1.15, 0, 1)) ** 0.8
    rc = np.where(V2 > 0.70, rc * np.maximum(np.cos((V2 - 0.70) / 0.30 * np.pi / 2), 0) ** 0.6, rc)
    r0 = head_r(A2[:, :1], y_band[:, :1]) + 0.011
    rc = np.maximum(rc, r0 * np.maximum(np.cos(phi), 0) ** 0.8)
    zshift = 0.030 * np.sin(phi)
    Pc = np.stack([cen[0] + rc * np.sin(A2), Yc, cen[2] + rc * np.cos(A2) + zshift], -1)
    Pc[:, -1] = Pc[:, -1].mean(0)
    V, T = sheet(Pc); UVc = surf_uv(Pc, 0.85)
    tb_ = np.linspace(-1.15, 1.15, 70); wv = np.linspace(0, 1, 14); A3, W3 = np.meshgrid(tb_, wv, indexing='ij')
    yb = band(A3)
    rin = head_r(A3, yb) + 0.008
    ext = 0.068 * np.maximum(np.cos(A3 / 1.15 * np.pi / 2), 0) ** 0.75
    rr3 = rin + ext * W3
    Pb = np.stack([cen[0] + rr3 * np.sin(A3), yb + 0.008 - 0.020 * W3 ** 1.3 * np.cos(A3 / 1.15 * np.pi / 2), cen[2] + rr3 * np.cos(A3)], -1)
    Pb2 = Pb.copy(); Pb2[..., 1] -= 0.007
    edge = np.stack([Pb[:, -1], Pb2[:, -1]], 1)
    V1, T1 = sheet(Pb); V2_, T2_ = sheet(Pb2); V3_, T3_ = sheet(edge)
    Vcap, Tcap, UVcap = merge([(V, T, UVc), (V1, T1, surf_uv(Pb, 0.85)), (V2_, T2_, surf_uv(Pb2, 0.85)), (V3_, T3_, surf_uv(edge, 0.85))])
    J, W = ch.rigid(len(Vcap), 'Head'); add('Parka_FlatCap', Vcap, Tcap, TWEED, J, W, UVcap)
    return ch, out
