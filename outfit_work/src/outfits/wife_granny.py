"""Wife: floral Victorian dress, ruffled white apron, ivory gloves, stockings, black croc pumps with gold chain."""
from build import *
from geo import *
from seated import Drape
from scipy.ndimage import gaussian_filter1d
WHO, OUT = 'wife', 'granny'
FLORAL = dict(name='granny_floral', tex='floral_color.png', normal='floral_normal.png', double=True, rough=0.9)
TRIM = dict(name='granny_trim', color=(0.020, 0.013, 0.015), rough=0.8, double=True)
APRON = dict(name='granny_apron', tex='apron_cotton_color.png', normal='ivory_cotton_normal.png', double=True, rough=0.92)
GLOVE = dict(name='granny_glove', tex='ivory_cotton_color.png', normal='ivory_cotton_normal.png', rough=0.95)
STOCK = dict(name='granny_stocking', color=(0.30, 0.195, 0.15), rough=0.65, double=True)
CROC = dict(name='granny_croc', tex='croc_color.png', normal='croc_normal.png', mr='croc_mr.png', rough=1.0, double=True)
GOLD = dict(name='granny_gold', color=(0.83, 0.60, 0.24), rough=0.28, metal=1.0, double=True)

def parts():
    ch = Ch(WHO); out = []
    hip = ch.bp('Hips'); cx, cz = hip[0], hip[2]
    Y_W, Y_H = 0.935, 0.055
    def add(name, V, T, mat, J, W, UV, seated=None): out.append(part(WHO, OUT, name, V, T, mat, J, W, UV, seated))
    # ---------- skirt ----------
    def prof(th, y):
        t = np.clip((Y_W - y) / (Y_W - Y_H), 0, 1); e = 0.25 * t + 0.75 * t ** 1.15
        a = 0.205 + (0.335 - 0.205) * e; bz = np.where(np.cos(th) > 0, 0.117, 0.104); b = bz + (0.315 - bz) * e
        return 1 / np.sqrt((np.sin(th) / a) ** 2 + (np.cos(th) / b) ** 2) + (0.003 + 0.015 * t) * np.cos(14 * th)
    D = Drape(ch, prof, Y_W, Y_H, floor_hem=0.092, C=176, R=72, fold_n=15, fold_amp=0.034, relax=10, foot_r=0.030, smooth=7.0)
    cols = np.r_[np.arange(D.C // 2, D.C), np.arange(0, D.C // 2 + 1)]
    Pg, Sg = D.P[cols], D.S[cols]
    V, T = sheet(Pg, True); UV = surf_uv(Sg, 0.58); J, W = ch.rigid(len(V), 'Hips')
    add('Granny_Skirt', V, T, FLORAL, J, W, UV, Sg.reshape(-1, 3))
    # ---------- bodice (lofted over the body volume of the original coat) ----------
    mats = ('coat_vc', 'shirt', 'lapel'); o = 0; VV = []; TT = []
    for m in mats:
        p = ch.prims[m]; VV.append(p['POSITION']); TT.append(p['idx'].reshape(-1, 3) + o); o += len(p['POSITION'])
    CV, CT = np.concatenate(VV), np.concatenate(TT)
    th = np.linspace(-np.pi, np.pi, 129); ys = np.linspace(0.905, 1.262, 44)
    RR = ray_radii(CV, CT, cx, cz, th[:-1], ys); RR = fill_smooth(RR, 2.5, 1.2)
    RR = np.r_[RR, RR[:1]]
    ext_y = np.linspace(1.268, 1.292, 6)[1:]; k = smoothstep((ext_y - 1.262) / 0.030)
    top = RR[:, -1:] * (1 - k) + 0.054 * k
    RR = np.concatenate([RR, top], 1); ys = np.r_[ys, ext_y]
    def body_r(t_, y_):
        t_, y_ = np.broadcast_arrays(t_, y_)
        fc = (t_ + np.pi) / (2 * np.pi) * 128; fr = np.interp(y_, ys, np.arange(len(ys)))
        return map_coordinates(RR, [fc, fr], order=1, mode='nearest')
    def on_body(t_, y_, off):
        r = body_r(t_, y_) + off
        return np.stack([cx + r * np.sin(t_), y_, cz + r * np.cos(t_)], -1)
    TH, YS = np.meshgrid(th, ys, indexing='ij'); Pb = on_body(TH, YS, 0.0)
    V, T = sheet(Pb)
    T = orient_outward(V, T, lambda c: np.stack([np.full(len(c), cx), c[:, 1], np.full(len(c), cz)], 1))
    src = ch.prims['coat_vc']; J, W = transfer_weights(V, src['POSITION'], src['JOINTS_0'], src['WEIGHTS_0'])
    low = V[:, 1] < 0.985
    Jr, Wr_ = ch.rigid(low.sum(), 'Spine'); J[low], W[low] = Jr, Wr_
    add('Granny_Bodice', V, T, FLORAL, J, W, surf_uv(Pb, 0.58))
    # ---------- sleeves + cuffs ----------
    p = ch.prims['sleeve']; Vs = p['POSITION'].copy(); Ts = p['idx'].reshape(-1, 3)
    N = normals(Vs, Ts)
    for sd in ('Left', 'Right'):
        a, b = ch.bp(sd + 'Arm'), ch.bp(sd + 'ForeArm'); ax = (b - a) / np.linalg.norm(b - a)
        sel = (Vs[:, 0] - cx) * (a[0] - cx) > 0; al = (Vs - a) @ ax
        Vs[sel] += N[sel] * (0.004 + 0.016 * np.exp(-((al[sel] - 0.055) / 0.065) ** 2))[:, None]
    idx, T2, UV = arm_uv(ch, Vs, Ts, 0.58)
    add('Granny_Sleeves', Vs[idx], T2, FLORAL, p['JOINTS_0'][idx], p['WEIGHTS_0'][idx], UV)
    p = ch.prims['cuff']; Vc = p['POSITION'].copy(); Tc = p['idx'].reshape(-1, 3)
    add('Granny_Cuffs', Vc + normals(Vc, Tc) * 0.002, Tc, TRIM, p['JOINTS_0'], p['WEIGHTS_0'], None)
    # ---------- high collar + trim ----------
    nk = ch.prims['skin_vc']
    def ring(y0, y1, r0, r1, frill=0.0, n=12):
        t_ = np.linspace(-np.pi, np.pi, 97); v = np.linspace(0, 1, n)
        TT_, VV_ = np.meshgrid(t_, v, indexing='ij'); r = r0 + (r1 - r0) * VV_ + frill * VV_ * np.cos(26 * TT_)
        P = np.stack([cx + r * np.sin(TT_), y0 + (y1 - y0) * VV_, cz + 0.001 + r * 1.02 * np.cos(TT_)], -1)
        return P
    for name, P, mat in (('Granny_Collar', ring(1.280, 1.316, 0.056, 0.052), FLORAL), ('Granny_CollarTrim', ring(1.311, 1.321, 0.054, 0.053, n=4), TRIM),
                         ('Granny_CollarLace', ring(1.318, 1.331, 0.0525, 0.058, frill=0.0035, n=6), APRON)):
        V, T = sheet(P); J, W = transfer_weights(V, nk['POSITION'], nk['JOINTS_0'], nk['WEIGHTS_0'])
        add(name, V, T, mat, J, W, surf_uv(P, 0.58 if mat is FLORAL else 0.12))
    # ---------- apron ----------
    def body_part(name, P, mat=APRON, tile=0.22):
        V, T = sheet(P); J, W = transfer_weights(V, src['POSITION'], src['JOINTS_0'], src['WEIGHTS_0'])
        low = V[:, 1] < 0.985
        if low.any(): J[low], W[low] = ch.rigid(low.sum(), 'Spine')
        add(name, V, T, mat, J, W, surf_uv(P, tile))
    t_ = np.linspace(-1, 1, 41); yv = np.linspace(0.945, 1.150, 30)
    A_, B_ = np.meshgrid(t_, yv, indexing='ij'); half = 0.62 - 0.14 * (B_ - 0.945) / 0.205
    body_part('Granny_ApronBib', on_body(A_ * half, B_, 0.007))
    # shoulder straps with standing ruffles
    for sgn, nm in ((1, 'L'), (-1, 'R')):
        u = np.linspace(0, 1, 90)
        yk = [0.955, 1.08, 1.17, 1.235, 1.262, 1.235, 1.17, 1.08, 0.955]
        tk = [0.50, 0.46, 0.47, 0.80, 1.571, 2.35, 2.67, 2.78, 2.78]
        uk = np.linspace(0, 1, len(yk))
        yc = gaussian_filter1d(np.interp(u, uk, yk), 2.5, mode='nearest'); tc = gaussian_filter1d(np.interp(u, uk, tk), 2.5, mode='nearest')
        rad = body_r(sgn * tc, yc)
        w = np.linspace(-1, 1, 7); dth = 0.017 / np.maximum(rad, 0.06)
        cen = on_body(sgn * tc, yc, 0.010)
        tan = np.gradient(cen, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        outw = cen - np.stack([np.full(len(u), cx), np.minimum(yc, 1.17), np.full(len(u), cz)], 1); outw /= np.linalg.norm(outw, axis=1, keepdims=True)
        lat = np.cross(tan, outw); lat /= np.linalg.norm(lat, axis=1, keepdims=True)
        ref = np.array([sgn * 1.0, 0.35, 0.0]); flip = np.sign(np.sum(lat * ref, 1)); flip[flip == 0] = 1
        lat *= gaussian_filter1d(flip, 1)[:, None]; lat /= np.linalg.norm(lat, axis=1, keepdims=True)
        P = cen[:, None] + lat[:, None] * (w * 0.017)[None, :, None]
        body_part(f'Granny_ApronStrap{nm}', P, tile=0.12)
        v = np.linspace(0, 1, 8); env = np.sin(np.pi * np.clip((u - 0.03) / 0.94, 0, 1)) ** 0.55
        wid = 0.040 * env
        ripple = np.sin(u * 2 * np.pi * 17)[:, None] * (0.010 * v ** 0.8)[None] * env[:, None]
        direc = 0.72 * lat + 0.70 * outw; direc /= np.linalg.norm(direc, axis=1, keepdims=True)
        nrm = np.cross(tan, direc); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        Pf = (cen + lat * 0.015)[:, None] + direc[:, None] * (wid[:, None] * v[None])[..., None] + nrm[:, None] * ripple[..., None]
        body_part(f'Granny_ApronRuffle{nm}', Pf, tile=0.12)
    # waistband
    t_ = np.linspace(-np.pi, np.pi, 129); yv = np.linspace(0.918, 0.962, 8)
    A_, B_ = np.meshgrid(t_, yv, indexing='ij')
    rb = np.maximum(body_r(A_, B_), prof(A_, np.minimum(B_, Y_W))) + 0.011
    P = np.stack([cx + rb * np.sin(A_), B_, cz + rb * np.cos(A_)], -1)
    body_part('Granny_ApronBand', P)
    # apron skirt + hem ruffle, mapped onto the dress drape
    def on_skirt(name, t0, t1, y0, y1, off_fn, nc, nr):
        a_ = np.linspace(t0, t1, nc); v = np.linspace(0, 1, nr)
        A2, V2 = np.meshgrid(a_, v, indexing='ij'); Yg = y0(A2) + (y1(A2) - y0(A2)) * V2
        off = off_fn(A2, V2); r = prof(A2, Yg) + off
        P = np.stack([cx + r * np.sin(A2), Yg, cz + r * np.cos(A2)], -1)
        V, T = sheet(P, True); J, W = ch.rigid(len(V), 'Hips')
        S = D.seated(V, J, W, offset=off.ravel(), ramp=0.02)
        add(name, V, T, APRON, J, W, surf_uv(S.reshape(P.shape), 0.22), S)
    hem = lambda a: 0.305 + 0.085 * (np.abs(a) / 1.55) ** 2.2
    flat = lambda a: np.full_like(a, 0.928)
    on_skirt('Granny_ApronSkirt', -1.55, 1.55, flat, hem, lambda a, v: 0.011 + 0 * a, 150, 60)
    on_skirt('Granny_ApronHemRuffle', -1.57, 1.57, lambda a: hem(a) + 0.012, lambda a: hem(a) - 0.052,
             lambda a, v: 0.016 + 0.004 * v + (0.004 + 0.011 * v) * np.cos(46 * a), 420, 7)
    # back bow
    for sgn in (1, -1):
        u = np.linspace(0, 1, 40); ph = u * 2 * np.pi
        base_ = on_body(np.array([np.pi]), np.array([0.94]), 0.022)[0]
        path = base_ + np.stack([sgn * 0.055 * (1 - np.cos(ph)) / 2, 0.028 * np.sin(ph), -0.010 * (1 - np.cos(ph))], 1)
        P = path[:, None] + np.array([0, 1.0, 0])[None, None] * (np.linspace(-1, 1, 5) * 0.014)[None, :, None]
        body_part(f'Granny_Bow{"L" if sgn > 0 else "R"}', P, tile=0.12)
        u = np.linspace(0, 1, 20)
        path = base_ + np.stack([sgn * (0.012 + 0.035 * u), -0.015 - 0.20 * u, -0.012 - 0.055 * u], 1)
        P = path[:, None] + np.array([1.0, 0, 0])[None, None] * (np.linspace(-1, 1, 5) * 0.016)[None, :, None]
        V, T = sheet(P); J, W = ch.rigid(len(V), 'Hips')
        S = D.seated(V, J, W, offset=np.full(len(V), 0.012), ramp=0.02)
        add(f'Granny_BowTail{"L" if sgn > 0 else "R"}', V, T, APRON, J, W, surf_uv(P, 0.12), S)
    # ---------- gloves ----------
    p = ch.prims['skin']; Vh = p['POSITION']; Th = p['idx'].reshape(-1, 3); Vg = Vh + normals(Vh, Th) * 0.0028
    add('Granny_Gloves', Vg, Th, GLOVE, p['JOINTS_0'], p['WEIGHTS_0'], np.stack([Vg[:, 0] + Vg[:, 2], Vg[:, 1]], 1) / 0.09)
    # ---------- stockings ----------
    p = ch.prims['trousers']; Vt = p['POSITION']; Tt = p['idx'].reshape(-1, 3)
    keep = (Vt[Tt][:, :, 1] < 0.40).all(1); Tk = Tt[keep]; used, inv = np.unique(Tk, return_inverse=True)
    Vk = Vt[used].copy(); Tk = inv.reshape(-1, 3)
    for sd in ('Left', 'Right'):
        a, b = ch.bp(sd + 'Leg'), ch.bp(sd + 'Foot'); sel = (Vk[:, 0] - cx) * (a[0] - cx) > 0
        tt = np.clip((Vk[sel, 1] - b[1]) / (a[1] - b[1]), 0, 1); axis = b + tt[:, None] * (a - b)
        rel = Vk[sel] - axis; rel[:, 1] = 0; Vk[sel] -= rel * (0.30 - 0.12 * tt)[:, None]
    add('Granny_Stockings', Vk, Tk, STOCK, p['JOINTS_0'][used], p['WEIGHTS_0'][used], None)
    # ---------- feet + pumps ----------
    for sd in ('Left', 'Right'):
        f, tb, te = ch.bp(sd + 'Foot'), ch.bp(sd + 'ToeBase'), ch.bp(sd + 'Toe_End')
        d = te - f; d[1] = 0; d /= np.linalg.norm(d); lat = np.array([d[2], 0, -d[0]])
        heel = np.array([f[0], 0, f[2]]) - d * 0.062; L = 0.262
        u = np.linspace(0, 1, 110)
        wid = np.interp(u, [0, .06, .2, .45, .68, .88, .97, 1], [.020, .033, .038, .038, .044, .041, .036, .026])
        ht = np.interp(u, [0, .08, .25, .5, .7, .88, .97, 1], [.066, .074, .072, .064, .055, .046, .038, .022])
        sole = np.interp(u, [0, .26, .42, .6, 1], [.030, .030, .012, .007, .007])
        ph = np.linspace(0, np.pi, 56); c_, s_ = np.cos(ph), np.sin(ph)
        sq = 2 / np.interp(u, [0, .6, .85, 1], [2.4, 2.6, 3.6, 4.2])
        X = wid[:, None] * np.sign(c_)[None] * np.abs(c_)[None] ** sq[:, None]
        Yp = sole[:, None] + ht[:, None] * s_[None] ** 0.8
        P = heel + (u * L)[:, None, None] * d + X[..., None] * lat + Yp[..., None] * np.array([0, 1.0, 0])
        V, T = sheet(P)
        uu = np.repeat(u[:, None], 56, 1); hh = np.repeat(s_[None] ** 0.8, 110, 0)
        open_ = ((uu - 0.355) / 0.305) ** 2 + ((hh - 1.0) / 0.50) ** 2 < 1
        fm = open_.reshape(-1)[T].any(1); Tu = T[~fm]
        us, inv = np.unique(Tu, return_inverse=True); uvU = surf_uv(P, 0.14)[us]; VU = V[us]; TU = inv.reshape(-1, 3)
        # sole + block heel
        xs = np.linspace(-1, 1, 9)
        Sb = heel + (u * L)[:, None, None] * d + (wid[:, None] * xs[None])[..., None] * lat + (sole[:, None] + 0 * xs[None])[..., None] * np.array([0, 1.0, 0])
        hu = np.linspace(0.01, 0.27, 24); tt = np.linspace(0, 2 * np.pi, 37)
        hc = heel + d * 0.14 * L
        Hb = np.zeros((37, 6, 3))
        for k, yv_ in enumerate(np.linspace(0.0, 0.031, 6)):
            r = 0.026 + 0.006 * yv_ / 0.031
            Hb[:, k] = hc + (np.cos(tt) * r)[:, None] * lat + (np.sin(tt) * r * 1.25)[:, None] * d + np.array([0, yv_, 0])
        cap = np.stack([Hb[:, 0], np.repeat((hc)[None], 37, 0)], 1)
        fs = Sb[u > 0.55].copy(); fs2 = fs.copy(); fs2[..., 1] = 0.0
        V1, T1 = sheet(Sb); V2, T2_ = sheet(Hb); V3, T3 = sheet(cap); V4, T4 = sheet(fs2)
        Vp, Tp, UVp = merge([(VU, TU, uvU), (V1, T1, surf_uv(Sb, 0.14)), (V2, T2_, surf_uv(Hb, 0.14)), (V3, T3, surf_uv(cap, 0.14)), (V4, T4, surf_uv(fs2, 0.14))])
        J, W = ch.rigid(len(Vp), sd + 'Foot'); add(f'Granny_Pump{sd}', Vp, Tp, CROC, J, W, UVp)
        # gold chain across the vamp
        uc = 0.735; y_top = np.interp(uc, u, sole + ht); ctr = heel + d * (uc * L) + np.array([0, y_top + 0.002, 0])
        ez = np.array([0, 1.0, 0]) + 0.35 * d; ez /= np.linalg.norm(ez); ey = np.cross(ez, lat)
        links = [torus_link(ctr - lat * 0.0125, lat, ey, ez, 0.018, 0.0115, 0.0031), torus_link(ctr + lat * 0.0125 + ez * 0.002, lat, ey, ez, 0.018, 0.0115, 0.0031)]
        Vl, Tl, UVl = merge(links); J, W = ch.rigid(len(Vl), sd + 'Foot'); add(f'Granny_Buckle{sd}', Vl, Tl, GOLD, J, W, UVl)
        # stockinged foot inside the pump
        uf = np.linspace(0.04, 0.90, 40); wf = np.interp(uf, u, wid) - 0.005; hf = np.interp(uf, u, ht) - 0.007; sf = np.interp(uf, u, sole) + 0.002
        ph2 = np.linspace(0, 2 * np.pi, 33)
        Pf = heel + (uf * L)[:, None, None] * d + (wf[:, None] * np.cos(ph2)[None])[..., None] * lat + (sf[:, None] + (hf / 2)[:, None] * (1 + np.sin(ph2))[None])[..., None] * np.array([0, 1.0, 0])
        av = np.linspace(0, 1, 16); ra = 0.031 + 0.003 * av
        Pa = np.array([f[0], 0, f[2]]) + (ra[:, None] * np.cos(ph2)[None])[..., None] * lat + (ra[:, None] * np.sin(ph2)[None])[..., None] * d + (0.035 + 0.14 * av)[:, None, None] * np.array([0, 1.0, 0])
        V1, T1 = sheet(Pf); V2, T2_ = sheet(Pa); Vf, Tf, UVf = merge([(V1, T1, None), (V2, T2_, None)])
        J, W = ch.rigid(len(Vf), sd + 'Foot'); add(f'Granny_Foot{sd}', Vf, Tf, STOCK, J, W, None)
    return ch, out
