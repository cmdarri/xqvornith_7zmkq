"""Shared builders for the winter outfits: closed long coat on the seated drape, lapels / fur shawl collar, scarf, gloves,
fur hats and snow shoes. Used by husband_overcoat.py and wife_wintercoat.py."""
from build import *
from geo import *
from seated import Drape
from scipy.ndimage import gaussian_filter1d, gaussian_filter

def M(name, **kw): d = dict(name=name); d.update(kw); return d

class Kit:
    def __init__(s, who, outfit, Y_W, Y_H, TOP, off=0.010, puff=None, fold_n=10, fold_amp=0.015, R=56):
        s.who, s.out, s.Y_W, s.Y_H, s.TOP = who, [], Y_W, Y_H, TOP
        s.outfit = outfit
        s.ch = ch = Ch(who)
        hip = ch.bp('Hips'); s.cx, s.cz = hip[0], hip[2]
        s.SKIN = ch.prims['skin']['mat']
        s.src = ch.prims['coat_vc']; s.nk = ch.prims['skin_vc']
        VV = []; TT = []; o = 0
        for m in ('coat_vc', 'rib', 'shirt', 'lapel'):
            p = ch.prims[m]; VV.append(p['POSITION']); TT.append(p['idx'].reshape(-1, 3) + o); o += len(p['POSITION'])
        CV, CT = np.concatenate(VV), np.concatenate(TT)
        s.th = th = np.linspace(-np.pi, np.pi, 145); s.ys = ys = np.linspace(Y_H, TOP, 96)
        RR = ray_radii(CV, CT, s.cx, s.cz, th[:-1], ys); RR = fill_smooth(RR, 3.0, 1.6); s.RR = np.r_[RR, RR[:1]]
        s.off = off
        s.D = Drape(ch, s.prof, Y_W, Y_H, C=176, R=R, fold_n=fold_n, fold_amp=fold_amp, relax=15, margin=0.019, smooth=4.5)
    # ---- surfaces
    def body_r(s, t_, y_):
        t_, y_ = np.broadcast_arrays(t_, y_)
        t_ = np.mod(t_ + np.pi, 2 * np.pi) - np.pi
        fc = (t_ + np.pi) / (2 * np.pi) * 144; fr = np.interp(y_, s.ys, np.arange(len(s.ys)))
        return map_coordinates(s.RR, [fc, fr], order=1, mode='nearest')
    def prof(s, t_, y_): return s.body_r(t_, y_) + s.off
    def on_body(s, t_, y_, off):
        r = s.body_r(t_, y_) + off
        return np.stack([s.cx + r * np.sin(t_), y_, s.cz + r * np.cos(t_)], -1)
    def add(s, name, V, T, mat, J, W, UV, seated=None, color=None, N=None):
        p = part(s.who, s.outfit, name, V, T, mat, J, W, UV, seated); p['color'] = color; p['N'] = N; s.out.append(p)
    def garment(s, name, P, mat, tile, off=None, drape=True, flip=False):
        ch = s.ch; V, T = sheet(P, flip); src = s.src
        J, W = transfer_weights(V, src['POSITION'], src['JOINTS_0'], src['WEIGHTS_0'])
        low = V[:, 1] < 1.0
        if low.any():
            k = smoothstep((1.0 - V[low, 1]) / 0.055)
            Jl, Wl = J[low], W[low]; hard = k > 0.999
            Jh, Wh = ch.rigid(hard.sum(), 'Hips' if drape else 'Spine'); Jl[hard], Wl[hard] = Jh, Wh; J[low], W[low] = Jl, Wl
        S = s.D.seated(V, J, W, offset=off, ramp=0.045) if drape and (V[:, 1] < s.Y_W).any() else None
        uvsrc = S.reshape(P.shape) if S is not None else P
        s.add(name, V, T, mat, J, W, surf_uv(uvsrc, tile), S)
    def on_neck(s, name, P, mat, tile):
        V, T = sheet(P); J, W = transfer_weights(V, s.nk['POSITION'], s.nk['JOINTS_0'], s.nk['WEIGHTS_0'])
        s.add(name, V, T, mat, J, W, surf_uv(P, tile))
    # ---- coat
    def shell(s, mat, tile, name='Coat_Shell', gap=0.02):
        n = 169; yv = s.ys[::-1]
        TH = np.linspace(-np.pi, np.pi, n)[:, None] * np.ones((1, len(yv))); YG = np.repeat(yv[None], n, 0)
        r = s.prof(TH, YG)
        s.garment(name, np.stack([s.cx + r * np.sin(TH), YG, s.cz + r * np.cos(TH)], -1), mat, tile)
    def sleeves(s, mat, cuff_mat, tile, grow=0.011, name='Sleeves'):
        ch = s.ch; p = ch.prims['sleeve']; Vs = p['POSITION'].copy(); Ts = p['idx'].reshape(-1, 3); N = normals(Vs, Ts)
        for sd in ('Left', 'Right'):
            a, b = ch.bp(sd + 'Arm'), ch.bp(sd + 'Hand'); ax = (b - a) / np.linalg.norm(b - a)
            sel = (Vs[:, 0] - s.cx) * (a[0] - s.cx) > 0; al = (Vs - a) @ ax
            Vs[sel] += N[sel] * (grow + 0.004 * np.sin(al[sel] * 2 * np.pi / 0.14) ** 2)[:, None]
        idx, T2, UV = arm_uv(ch, Vs, Ts, tile)
        s.add(name, Vs[idx], T2, mat, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], UV)
        p = ch.prims['cuff']; Vc = p['POSITION'].copy(); Tc = p['idx'].reshape(-1, 3); Vc = Vc + normals(Vc, Tc) * (grow - 0.002)
        idx, T2, UV = arm_uv(ch, Vc, Tc, tile)
        s.add(name.replace('Sleeves', 'Cuffs'), Vc[idx], T2, cuff_mat, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], UV)
    def buttons(s, mat, ys, r0=0.0085, lift=0.0075):
        for q, yc in enumerate(ys):
            a_ = np.linspace(0, 2 * np.pi, 17); rr_ = np.linspace(0.0005, r0, 4)
            TH3 = 0.0 + (rr_[None] * np.cos(a_)[:, None]) / 0.23; YG3 = yc + rr_[None] * np.sin(a_)[:, None]
            r3 = s.prof(TH3, YG3) + lift
            s.garment(f'Button{q}', np.stack([s.cx + r3 * np.sin(TH3), YG3, s.cz + r3 * np.cos(TH3)], -1), mat, 0.05)
    def pockets(s, mat, tile, yhi=0.845, ylo=0.790, t0=0.52, t1=1.20):
        for sgn, nm in ((1, 'L'), (-1, 'R')):
            t_ = np.linspace(t0, t1, 30) * sgn; yv2 = np.linspace(yhi, ylo, 12)
            A2, B2 = np.meshgrid(t_, yv2, indexing='ij'); r2 = s.prof(A2, B2) + 0.006
            s.garment(f'Pocket{nm}', np.stack([s.cx + r2 * np.sin(A2), B2, s.cz + r2 * np.cos(A2)], -1), mat, tile)
    def lapels(s, mat, tile, y_lo, y_hi, a_in_hi, a_out_hi, a_apex=0.03):
        for sgn, nm in ((1, 'L'), (-1, 'R')):
            u = np.linspace(0, 1, 28); sv = np.linspace(0, 1, 9)
            Y = y_lo + (y_hi - y_lo) * u[:, None] * np.ones((1, 9))
            ai = a_apex + (a_in_hi - a_apex) * u[:, None] ** 1.1; ao = a_apex + 0.012 + (a_out_hi - a_apex) * u[:, None] ** 0.85
            A = (ai + (ao - ai) * sv[None]) * sgn
            roll = 0.006 + 0.007 * np.sin(np.pi * sv[None]) ** 0.7 + 0.004 * sv[None]
            r = s.body_r(A, Y) + s.off + roll
            s.garment(f'Lapel{nm}', np.stack([s.cx + r * np.sin(A), Y, s.cz + r * np.cos(A)], -1), mat, tile, drape=False, flip=sgn < 0)
    def collar_ring(s, mat, tile, y0, y1, r0, r1, a_gap, name='Collar'):
        t_ = np.linspace(a_gap, 2 * np.pi - a_gap, 97); v = np.linspace(0, 1, 10)
        TT_, VV_ = np.meshgrid(t_, v, indexing='ij'); r = r0 + (r1 - r0) * VV_ ** 1.4
        P = np.stack([s.cx + r * np.sin(TT_), y0 + (y1 - y0) * VV_ - 0.012 * VV_ ** 2 * (0.5 + 0.5 * np.cos(TT_)), s.cz + 0.001 + r * 1.02 * np.cos(TT_)], -1)
        s.on_neck(name, P, mat, tile)
    # ---- scarf (tube around the neck + tails lying on the chest)
    def scarf(s, mat, y_neck, r_extra=0.019, ra=0.028, rb=0.026, tails=((0.075, 0.085), (-0.060, 0.070)), tile=0.12, tail_w=0.046, tail_len=0.20):
        NV = s.nk['POSITION']
        sel = (NV[:, 1] > y_neck - 0.03) & (NV[:, 1] < y_neck + 0.03)
        nc = NV[sel].mean(0); nr = np.percentile(np.hypot(NV[sel, 0] - nc[0], NV[sel, 2] - nc[2]), 90)
        u = np.linspace(0, 1, 120, endpoint=False); ang = u * 2 * np.pi
        fr = 0.5 + 0.5 * np.cos(ang)
        rr = nr + r_extra + 0.004 * np.sin(5 * ang)
        yy = y_neck - 0.016 * fr + 0.004 * np.sin(3 * ang)
        path = np.stack([nc[0] + rr * np.sin(ang), yy, nc[2] + rr * np.cos(ang)], 1)
        path = np.concatenate([path, path[:1]])
        t, n, b = path_frames(path, np.array([0, 1.0, 0]))
        G = sweep(path, n, b, np.full(len(path), ra), np.full(len(path), rb), 22, 2.4)
        G = np.concatenate([G, G[:, :1]], 1)
        V, T = sheet(G); J, W = transfer_weights(V, NV, s.nk['JOINTS_0'], s.nk['WEIGHTS_0'])
        s.add('Scarf_Wrap', V, T, mat, J, W, surf_uv(G, tile))
        for q, (a0, drift) in enumerate(tails):
            v = np.linspace(0, 1, 28); wv = np.linspace(-1, 1, 5)
            A = a0 + drift * v ** 1.1 * 0.6; Y = y_neck - 0.012 - tail_len * v
            r = s.body_r(A, np.maximum(Y, s.ys[0] + 0.01)) + s.off + 0.014 + 0.004 * np.sin(v * 9)
            cen = np.stack([s.cx + r * np.sin(A), Y, s.cz + r * np.cos(A)], -1)
            tan = np.gradient(cen, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
            out = cen - np.stack([np.full(len(v), s.cx), Y, np.full(len(v), s.cz)], 1); out /= np.linalg.norm(out, axis=1, keepdims=True)
            lat = np.cross(tan, out); lat /= np.linalg.norm(lat, axis=1, keepdims=True)
            P = cen[:, None] + lat[:, None] * (wv[None, :, None] * (tail_w / 2) * (1 - 0.15 * v[:, None, None]))
            V, T = sheet(P); J, W = transfer_weights(V, s.src['POSITION'], s.src['JOINTS_0'], s.src['WEIGHTS_0'])
            low = V[:, 1] < 1.0
            if low.any(): J[low], W[low] = s.ch.rigid(low.sum(), 'Spine')
            s.add(f'Scarf_Tail{q}', V, T, mat, J, W, surf_uv(P, tile))
    # ---- gloves
    def gloves(s, mat, tile=0.09, grow=0.0030, name='Gloves', uv=True):
        p = s.ch.prims['skin']; Vh = p['POSITION']; Th = p['idx'].reshape(-1, 3); Vg = Vh + normals(Vh, Th) * grow
        s.add(name, Vg, Th, mat, p['JOINTS_0'], p['WEIGHTS_0'], np.stack([Vg[:, 0] + Vg[:, 2], Vg[:, 1]], 1) / tile if uv else None)
    # ---- fur tube along a path (rim / shawl collar) with guard-hair blades
    def fur_tube(s, name, path, ra, rb, sides, noise, seed, mat, hair_mat, tile, wsrc, hairs=0, hair_len=(0.010, 0.020), rigid=None, hair_tile=None):
        t, n, b = path_frames(path, np.array([0, 1.0, 0]))
        G = sweep(path, n, b, ra, rb, sides)
        rng = np.random.default_rng(seed); z = rng.standard_normal(G.shape[:2])
        z = gaussian_filter(z, (0.8, 0.8), mode=('nearest', 'wrap')); z /= np.abs(z).max()
        d = G - path[:, None]; G = G + d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9) * (noise * (0.55 + z))[..., None]
        G = np.concatenate([G, G[:, :1]], 1)
        V, T = sheet(G)
        if rigid: J, W = s.ch.rigid(len(V), rigid)
        else: J, W = transfer_weights(V, wsrc['POSITION'], wsrc['JOINTS_0'], wsrc['WEIGHTS_0'])
        s.add(name, V, T, mat, J, W, surf_uv(G, tile))
        if hairs:
            Nn = normals(V, T); pick = rng.choice(len(V), hairs); base_ = V[pick]
            ctr = path[np.minimum(pick // G.shape[1], len(path) - 1)]
            nn = base_ - ctr; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
            tv = np.cross(nn, rng.standard_normal(nn.shape)); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9
            L = rng.uniform(*hair_len, (len(pick), 1)); tip = base_ + nn * L + rng.standard_normal(nn.shape) * 0.005 - np.array([0, 0.006, 0])
            HV = np.stack([base_ - tv * 0.0019, base_ + tv * 0.0019, tip], 1).reshape(-1, 3)
            HT = np.arange(len(HV)).reshape(-1, 3); HT = np.concatenate([HT, HT[:, ::-1]])
            HU = np.tile(np.array([[0, 0], [0.06, 0], [0.03, 0.3]]), (len(pick), 1)) + np.repeat(rng.random((len(pick), 2)), 3, 0)
            s.add(name + 'Hairs', HV, HT, hair_mat, np.repeat(J[pick], 3, 0), np.repeat(W[pick], 3, 0), HU, N=np.repeat(nn, 3, 0))
    # ---- fur hat
    def hat(s, mat, tile, rim_mat, rim_tile, yb_front, yb_back, y_top, off0, off_b, crown_h, wall_p=0.85, rim_r=(0.018, 0.015), rim_noise=0.006, hairs=0, hair_len=(0.010, 0.020), crown_hairs=0, hair_mat=None, noise=0.004, name='Hat', seed=9):
        ch = s.ch
        face = {p_['matname']: p_ for p_ in read_prims(g, ch.face_node)}; hair = {p_['matname']: p_ for p_ in read_prims(g, ch.hair_node)}
        VV = [face['skin_vc']['POSITION']]; TT = [face['skin_vc']['idx'].reshape(-1, 3)]; o = len(VV[0])
        for k_, p_ in hair.items():
            if k_.startswith('hair'): VV.append(p_['POSITION']); TT.append(p_['idx'].reshape(-1, 3) + o); o += len(p_['POSITION'])
        HV, HT = np.concatenate(VV), np.concatenate(TT)
        top_y = face['skin_vc']['POSITION'][:, 1].max()
        cen = np.array([face['skin_vc']['POSITION'][:, 0].mean(), 0, (face['skin_vc']['POSITION'][:, 2].min() + face['skin_vc']['POSITION'][:, 2].max()) / 2])
        tt_ = np.linspace(-np.pi, np.pi, 145); ysh = np.linspace(min(yb_front, yb_back) - 0.02, y_top, 44)
        HR = ray_radii(HV, HT, cen[0], cen[2], tt_[:-1], ysh); HR = fill_smooth(HR, 2.5, 1.0); HR = np.r_[HR, HR[:1]]
        def head_r(t_, y_):
            t_, y_ = np.broadcast_arrays(t_, y_)
            fc = (np.mod(t_ + np.pi, 2 * np.pi)) / (2 * np.pi) * 144; fr = np.interp(y_, ysh, np.arange(len(ysh)))
            return map_coordinates(HR, [fc, fr], order=1, mode='nearest')
        v = np.linspace(0, 1, 52); A, Vv = np.meshgrid(tt_, v, indexing='ij')
        front = 0.5 + 0.5 * np.cos(A)
        yb = yb_back + (yb_front - yb_back) * smoothstep(front * 1.1)
        sw = np.clip(Vv / 0.78, 0, 1); c = np.clip((Vv - 0.78) / 0.22, 0, 1)
        Y = yb + (y_top - yb) * sw ** wall_p + crown_h * np.sin(c * np.pi / 2) ** 0.8
        Yc = np.minimum(Y, y_top - 0.02)
        r = np.maximum(head_r(A, Yc), head_r(A, yb + 0.02) * 0.93) + off0 + off_b * np.sin(np.pi * sw) ** 0.8
        rng = np.random.default_rng(seed); z = gaussian_filter(rng.standard_normal(A.shape), (1.2, 1.2), mode=('wrap', 'nearest')); z /= np.abs(z).max()
        r = (r + noise * z) * np.maximum(np.cos(c * np.pi / 2), 0) ** 0.55
        P = np.stack([cen[0] + r * np.sin(A), Y, cen[2] + r * np.cos(A)], -1)
        V, T = sheet(P); J, W = ch.rigid(len(V), 'Head')
        s.add(name, V, T, mat, J, W, surf_uv(P, tile))
        if crown_hairs:
            rg = np.random.default_rng(seed + 5); ok = np.where(V[:, 1] > yb.min() + 0.015)[0]; pick = rg.choice(ok, crown_hairs)
            Nn = normals(V, T)[pick]; out_ = V[pick] - np.array([cen[0], V[pick][:, 1].mean() - 0.04, cen[2]]); Nn = Nn * np.sign(np.sum(Nn * out_, 1, keepdims=True) + 1e-9)
            base_ = V[pick]; tv = np.cross(Nn, rg.standard_normal(Nn.shape)); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9
            L = rg.uniform(*hair_len, (len(pick), 1)); tip = base_ + Nn * L + rg.standard_normal(Nn.shape) * 0.003
            HV2 = np.stack([base_ - tv * 0.0016, base_ + tv * 0.0016, tip], 1).reshape(-1, 3)
            HT2 = np.arange(len(HV2)).reshape(-1, 3); HT2 = np.concatenate([HT2, HT2[:, ::-1]])
            HU2 = np.tile(np.array([[0, 0], [0.06, 0], [0.03, 0.3]]), (len(pick), 1)) + np.repeat(rg.random((len(pick), 2)), 3, 0)
            J2, W2 = ch.rigid(len(HV2), 'Head'); s.add(name + 'Fur', HV2, HT2, hair_mat, J2, W2, HU2, N=np.repeat(Nn, 3, 0))
        # thick rolled fur rim
        ang = np.linspace(-np.pi, np.pi, 120, endpoint=False)
        fr_ = 0.5 + 0.5 * np.cos(ang); yr = yb_back + (yb_front - yb_back) * smoothstep(fr_ * 1.1) + 0.006
        rr = head_r(ang, yr) + off0 + 0.004
        path = np.stack([cen[0] + rr * np.sin(ang), yr, cen[2] + rr * np.cos(ang)], 1); path = np.concatenate([path, path[:1]])
        s.fur_tube(name + 'Rim', path, np.full(len(path), rim_r[0]), np.full(len(path), rim_r[1]), 20, rim_noise, seed + 1, rim_mat, hair_mat, rim_tile, None, hairs=hairs, hair_len=hair_len, rigid='Head')
        return head_r, cen, top_y
    # ---- shoes / boots
    def shoes(s, spec):
        ch = s.ch; X = spec
        for sd in ('Left', 'Right'):
            f, tb, te = ch.bp(sd + 'Foot'), ch.bp(sd + 'ToeBase'), ch.bp(sd + 'Toe_End')
            d = te - f; d[1] = 0; d /= np.linalg.norm(d); lat = np.array([d[2], 0, -d[0]]); UP = np.array([0, 1.0, 0])
            L = X['L']; heel = np.array([f[0], 0, f[2]]) - d * X['heel']; nu, npz = 130, 64
            u = np.linspace(0, 1, nu); uk = [0, .06, .2, .45, .68, .84, .94, 1]
            wid = np.interp(u, uk, X['wid']); ht = np.interp(u, [0, .08, .25, .5, .7, .86, .95, 1], X['ht'])
            sole = np.full(nu, X['sole_t'])
            ph = np.linspace(0, np.pi, npz); c_, s_ = np.cos(ph), np.sin(ph)
            sq = 2 / np.interp(u, [0, .6, .85, 1], X.get('sq', [2.4, 2.5, 2.8, 3.0]))
            Xo = wid[:, None] * np.sign(c_)[None] * np.abs(c_)[None] ** sq[:, None]
            Yp = sole[:, None] + ht[:, None] * s_[None] ** 0.8
            P = heel + (u * L)[:, None, None] * d + Xo[..., None] * lat + Yp[..., None] * UP
            V, T = sheet(P)
            uu = np.repeat(u[:, None], npz, 1); hh = np.repeat(s_[None] ** 0.8, nu, 0)
            keep = np.ones(V.shape[0], bool)
            if X.get('opening'):
                uc, ur = X['opening']; f_ = ((uu - uc) / ur) ** 2 + ((hh - 1.0) / 0.55) ** 2
                Tu = T[~(f_.reshape(-1)[T] < 1).any(1)]
            else: Tu = T
            us, inv = np.unique(Tu, return_inverse=True); VU = V[us]; TU = inv.reshape(-1, 3); UVU = surf_uv(P, X['tile'])[us]
            # shaft around the ankle
            av = np.linspace(0, 1, 18); ph2 = np.linspace(0, 2 * np.pi, 33)
            ra = X['shaft_r'] + 0.0 * av; yv_ = X['sole_t'] + 0.004 + (X['shaft_h'] - X['sole_t'] - 0.004) * av
            Pa = np.array([f[0], 0, f[2]]) + (ra[:, None] * np.cos(ph2)[None] * X.get('shaft_w', 1.0))[..., None] * lat + (ra[:, None] * np.sin(ph2)[None] * X.get('shaft_d', 1.12))[..., None] * d + yv_[:, None, None] * UP
            Pa = Pa + d * X.get('shaft_back', 0.0)
            Vsh, Tsh = sheet(Pa)
            Vup, Tup, UVup = merge([(VU, TU, UVU), (Vsh, Tsh, surf_uv(Pa, X['tile']))])
            J, W = ch.rigid(len(Vup), sd + 'Foot'); s.add(f'{X["tag"]}_Upper{sd}', Vup, Tup, X['mat'], J, W, UVup)
            # soles: midsole slab + dark outsole slab
            ws = wid + X.get('sole_over', 0.004); xs = np.linspace(-1, 1, 9)
            def slab(y0, y1, shrink):
                top = heel + (u * L)[:, None, None] * d + ((ws - shrink)[:, None] * xs[None])[..., None] * lat + y1 * UP
                bot = top.copy(); bot[..., 1] = y0
                V1, T1 = sheet(top); V2, T2_ = sheet(bot)
                wl = np.stack([top[:, 0], bot[:, 0]], 1); wr = np.stack([top[:, -1], bot[:, -1]], 1)
                V3, T3 = sheet(wl); V4, T4 = sheet(wr)
                cap1 = np.stack([top[0], bot[0]], 1); cap2 = np.stack([top[-1], bot[-1]], 1)
                V5, T5 = sheet(cap1); V6, T6 = sheet(cap2)
                return merge([(V1, T1, None), (V2, T2_, None), (V3, T3, None), (V4, T4, None), (V5, T5, None), (V6, T6, None)])
            Vm, Tm, _ = slab(X['out_t'], X['sole_t'], 0.0)
            J, W = ch.rigid(len(Vm), sd + 'Foot'); s.add(f'{X["tag"]}_Midsole{sd}', Vm, Tm, X['sole_mat'], J, W, None)
            Vo, To, _ = slab(0.0, X['out_t'], 0.002)
            J, W = ch.rigid(len(Vo), sd + 'Foot'); s.add(f'{X["tag"]}_Outsole{sd}', Vo, To, X['out_mat'], J, W, None)
            # collar of the opening
            if X.get('collar'):
                cm, ctile = X['collar_mat'], X['collar_tile']
                ang = np.linspace(0, 2 * np.pi, 96, endpoint=False)
                cr = X['shaft_r'] + X.get('collar_out', 0.004)
                path = np.array([f[0], X['shaft_h'] - 0.004, f[2]]) + (cr * np.cos(ang) * X.get('shaft_w', 1.0))[:, None] * lat + (cr * np.sin(ang) * X.get('shaft_d', 1.12))[:, None] * d + d * X.get('shaft_back', 0.0)
                path = np.concatenate([path, path[:1]])
                s.fur_tube(f'{X["tag"]}_Collar{sd}', path, np.full(len(path), X['collar'][0]), np.full(len(path), X['collar'][1]), 14, 0.004, 31, cm, cm, ctile, None, rigid=sd + 'Foot')
            # foot inside
            uf = np.linspace(0.04, 0.86, 40); wf = np.interp(uf, u, wid) - 0.006; hf = np.interp(uf, u, ht) - 0.008; sf = np.interp(uf, u, sole) + 0.003
            endk = np.minimum(1, np.minimum(uf - 0.03, 0.87 - uf) / 0.06) ** 0.5; wf *= endk
            Pf = heel + (uf * L)[:, None, None] * d + (wf[:, None] * np.cos(ph2)[None])[..., None] * lat + (sf[:, None] + (hf / 2)[:, None] * (1 + np.sin(ph2))[None])[..., None] * UP
            V1, T1 = sheet(Pf); Vf, Tf, _ = merge([(V1, T1, None)])
            J, W = ch.rigid(len(Vf), sd + 'Foot'); s.add(f'{X["tag"]}_Foot{sd}', Vf, Tf, X['sock_mat'], J, W, None)
