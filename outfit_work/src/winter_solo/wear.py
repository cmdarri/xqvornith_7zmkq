"""The three winter looks and the glasses."""
from kit import *

UP = np.array([0, 1.0, 0])

def tube(path, ra, rb, sides=12, up=UP, cap=False):
    path = np.asarray(path, float); n_ = len(path)
    t, n, b = path_frames(path, up)
    G_ = sweep(path, n, b, np.broadcast_to(ra, n_).astype(float), np.broadcast_to(rb, n_).astype(float), sides)
    G_ = np.concatenate([G_, G_[:, :1]], 1)
    if cap:
        G_ = np.concatenate([np.repeat(path[:1][:, None], G_.shape[1], 1), G_, np.repeat(path[-1:][:, None], G_.shape[1], 1)], 0)
    V, T = sheet(G_); return V, T, surf_uv(G_, 0.05)

def spline(pts, n):
    pts = np.asarray(pts, float); P = np.concatenate([2 * pts[:1] - pts[1:2], pts, 2 * pts[-1:] - pts[-2:-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)

def slab(P, thick_dir, thick):
    """two layers of grid P plus edge walls"""
    Q = P - thick_dir * thick
    items = []
    for g_ in (P, Q, np.stack([P[0], Q[0]], 0), np.stack([P[-1], Q[-1]], 0), np.stack([P[:, 0], Q[:, 0]], 1), np.stack([P[:, -1], Q[:, -1]], 1)):
        V, T = sheet(g_); items.append((V, T, surf_uv(g_, 0.09)))
    return merge(items)

# ----------------------------------------------------------------- shared materials
BRASS = M('w_brass', color=(0.45, 0.30, 0.09), rough=0.32, metal=0.85)
HORN = M('w_horn', tex='tortoise', rough=0.35)
SOLE_D = M('w_sole_dark', color=(0.020, 0.015, 0.012), rough=0.8)
SOLE_G = M('w_sole_gum', color=(0.23, 0.11, 0.04), rough=0.8)
SOCK = M('w_sock', color=(0.05, 0.045, 0.045), rough=0.95)

def chelsea(mat, sole, tag='Boot', collar=None, sole_t=0.026, out_t=0.010, wide=1.0, shaft_h=0.125, shaft_r=0.043):
    d = dict(tag=tag, L=0.282, heel=0.068, wid=[w * wide for w in [.026, .039, .045, .046, .049, .043, .031, .014]],
             ht=[.066, .072, .070, .062, .056, .046, .034, .017], sole_t=sole_t, out_t=out_t, shaft_r=shaft_r, shaft_h=shaft_h,
             opening=(0.34, 0.26), tile=0.12, mat=mat, sole_mat=sole, out_mat=SOLE_D, sock_mat=SOCK)
    if collar: d.update(collar=(0.015, 0.013), collar_mat=collar, collar_tile=0.07)
    return d

def scarf_tail(w, parent, name, ang, y_top, y_bot, width, mat, phase, lift):
    y = np.linspace(y_top, y_bot, 40); v = np.linspace(0, 1, 40)
    A = ang + 0.06 * np.sign(ang) * v
    r = w.body_r(A, y) + w.off + lift + 0.004 * np.sin(v * 7 + phase)
    cen = np.stack([w.cx + r * np.sin(A), y, w.cz + r * np.cos(A)], -1)
    cen[:, 2] = gaussian_filter1d(cen[:, 2], 2, mode='nearest')
    out = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
    lat = np.cross(out, UP); lat /= np.linalg.norm(lat, axis=1, keepdims=True)
    wv = np.linspace(-1, 1, 11)
    ww = (width / 2) * np.interp(v, [0, .15, 1], [0.55, 0.85, 1.0])
    P = cen[:, None] + lat[:, None] * (wv[None, :, None] * ww[:, None, None]) + out[:, None] * (0.0035 * np.cos(wv * 2.6)[None, :, None])
    pts = np.array([cen[i] for i in (0, 10, 20, 30, 39)])
    ci = w.chain(name, parent, pts, stiff=0.050, damp=0.13, grav=0.45, front=(0, 0, 1))
    V, T, UVs = slab(P, np.broadcast_to(np.array([0, 0, 1.0]), P.shape), 0.006)
    u = np.clip((y_top - V[:, 1]) / (y_top - y_bot), 0, 1)
    w.chain_part(ci, name, V, T, mat, UVs, u)
    # fringe
    rng = np.random.default_rng(int(phase * 10) + 3); items = []
    for k in range(17):
        q = -0.96 + 0.12 * k
        a = cen[-1] + lat[-1] * q * ww[-1]
        b = a + np.array([rng.normal(0, .002), -rng.uniform(.022, .030), rng.normal(0, .0015)])
        items.append(tube(np.linspace(a, b, 4), 0.0021, 0.0021, 6, up=np.array([0, 0, 1.0])))
    V, T, UVf = merge(items)
    w.chain_part(ci, name + 'Fringe', V, T, mat, UVf, np.ones(len(V)))

# ----------------------------------------------------------------- hats
def fedora(w, felt, band):
    head_r, cen, top = w.head()
    t = np.linspace(-np.pi, np.pi, 145); front = 0.5 + 0.5 * np.cos(t)
    yb = 1.626 + 0.030 * smoothstep(front * 1.1)
    base = np.maximum(head_r(t, yb), head_r(t, yb + 0.03)) + 0.010
    base = gaussian_filter1d(base, 3, mode='wrap')
    at = lambda r, y: np.stack([cen[0] + r * np.sin(t)[:, None], y, cen[2] + r * np.cos(t)[:, None]], -1)
    v = np.linspace(0, 1, 30)
    Y = yb[:, None] + (1.762 - yb)[:, None] * v[None]
    R = base[:, None] * (1 - 0.20 * v[None] ** 2.4)
    R = np.maximum(R, head_r(np.repeat(t[:, None], 30, 1), np.minimum(Y, 1.71)) + 0.006)
    pinch = np.exp(-((np.abs(t) - 0.55) / 0.28) ** 2)
    R = R * (1 - 0.13 * pinch[:, None] * v[None] ** 3)
    k = np.linspace(0, 1, 22)[1:]
    Rt = R[:, -1:] * np.clip(1 - k[None] ** 1.0, 0.001, 1)
    Yt = 1.762 + 0.010 * np.sin(np.pi * np.clip(k * 2.2, 0, 1))[None] - 0.024 * smoothstep((k - 0.25) / 0.6)[None] * (0.55 + 0.45 * np.abs(np.sin(t)))[:, None] ** 0.3
    Yt = np.repeat(Yt, 1, 0) * np.ones((len(t), 1))
    crown = at(np.concatenate([R, Rt], 1), np.concatenate([Y, Yt], 1))
    V, T = sheet(crown); w.rigid_add('Fedora_Crown', V, T, felt, surf_uv(crown, 0.18))
    s_ = np.linspace(0, 1, 12)
    Rb = base[:, None] - 0.002 + (0.046 + 0.008 * front[:, None]) * s_[None]
    Yb = yb[:, None] + 0.003 - 0.010 * s_[None] * front[:, None] ** 3 + 0.016 * s_[None] ** 2 * (1 - front[:, None] ** 1.5)
    brim = at(Rb, Yb)
    V, T, U = slab(brim, np.broadcast_to(UP, brim.shape), 0.0045); w.rigid_add('Fedora_Brim', V, T, felt, U)
    V, T, U = tube(brim[:, -1] - UP * 0.0022, 0.0032, 0.0032, 8); w.rigid_add('Fedora_BrimEdge', V, T, felt, U)
    bv = np.linspace(0.02, 0.24, 6)
    Yr = yb[:, None] + (1.762 - yb)[:, None] * bv[None]
    Rr = np.maximum(base[:, None] * (1 - 0.20 * bv[None] ** 2.4), head_r(np.repeat(t[:, None], 6, 1), Yr) + 0.006) + 0.0028
    ribbon = at(Rr, Yr)
    V, T = sheet(ribbon); w.rigid_add('Fedora_Ribbon', V, T, band, surf_uv(ribbon, 0.10))

def cap_shell(w, yb_front, yb_back, y_top, off, puff, name, mat, tile, cuff=None, cuff_mat=None):
    head_r, cen, top = w.head()
    t = np.linspace(-np.pi, np.pi, 145); front = 0.5 + 0.5 * np.cos(t)
    yb = yb_back + (yb_front - yb_back) * smoothstep(front * 1.1)
    base = gaussian_filter1d(head_r(t, yb + 0.012), 3, mode='wrap') + off
    v = np.linspace(0, 1, 46); T_ = np.repeat(t[:, None], 46, 1)
    sw = np.sin(v * np.pi / 2)
    Y = yb[:, None] + (y_top - yb)[:, None] * sw[None]
    fit = head_r(T_, np.minimum(Y, 1.708)) + off
    R = np.maximum(fit, base[:, None] * np.cos(v * np.pi / 2)[None] ** 0.55) + puff * np.sin(np.pi * v)[None] ** 0.8
    R = R * (np.clip((1 - v) / 0.22, 0, 1) ** 0.55)[None] + 0.0004
    P = np.stack([cen[0] + R * np.sin(T_), Y, cen[2] + R * np.cos(T_)], -1)
    V, T = sheet(P); w.rigid_add(name, V, T, mat, surf_uv(P, tile))
    if cuff:
        k = np.linspace(0, 1, 10); Tc = np.repeat(t[:, None], 10, 1)
        Yc = yb[:, None] - 0.004 + cuff * k[None]
        Rc = np.maximum(head_r(Tc, Yc) + off, base[:, None]) + 0.006 + 0.005 * np.sin(np.pi * k)[None] ** 0.5 - 0.006 * ((k == 0) | (k == 1))[None]
        C = np.stack([cen[0] + Rc * np.sin(Tc), Yc, cen[2] + Rc * np.cos(Tc)], -1)
        V, T = sheet(C); w.rigid_add(name + 'Cuff', V, T, cuff_mat, surf_uv(C, tile))
    return head_r, cen, t, yb, base

def beanie(w, mat, pom):
    head_r, cen, *_ = cap_shell(w, 1.648, 1.598, 1.766, 0.010, 0.007, 'Beanie', mat, 0.14, cuff=0.042, cuff_mat=mat)
    c = np.array([cen[0], 1.795, cen[2] - 0.004]); r = 0.033
    a = np.linspace(0, 2 * np.pi, 33); b = np.linspace(0.02, np.pi - 0.02, 20)
    A, B = np.meshgrid(a, b, indexing='ij')
    P = c + r * np.stack([np.sin(B) * np.sin(A), np.cos(B), np.sin(B) * np.cos(A)], -1)
    V, T = sheet(P)
    ci = w.chain('Pom', 'Head', [c - UP * 0.040, c], stiff=0.11, damp=0.06, grav=0.0)
    w.chain_part(ci, 'Beanie_Pom', V, T, pom, surf_uv(P, 0.07), np.zeros(len(V)), rigid_all=True)
    w.fuzz('tmp', V, T, pom, 'Head', 2600, (0.006, 0.012), 0.0012, 4)
    f = w.out.pop(); w.chain_part(ci, 'Beanie_PomFuzz', f['V'], f['T'], pom, f['UV'], np.zeros(len(f['V'])), N=f['N'], rigid_all=True)

def trapper(w, leather, sherpa):
    head_r, cen, t, yb, base = cap_shell(w, 1.650, 1.596, 1.772, 0.013, 0.012, 'Trapper', leather, 0.18)
    # crown seams
    for k, a in enumerate((-1.57, 0.0, 1.57, 3.14)):
        ys = np.linspace(np.interp(a, t, yb) + 0.045, 1.765, 26)
        rr = head_r(np.full(26, a), np.minimum(ys, 1.708)) + 0.026
        rr = np.minimum(rr, np.interp(ys, [1.60, 1.70, 1.74, 1.765], [0.20, 0.13, 0.085, 0.022]))
        path = np.stack([cen[0] + rr * np.sin(a), ys, cen[2] + rr * np.cos(a)], 1)
    # fur roll round the edge
    path = np.stack([cen[0] + (base + 0.004) * np.sin(t), yb + 0.006, cen[2] + (base + 0.004) * np.cos(t)], 1)
    V, T, U = tube(path, 0.015, 0.014, 18); w.rigid_add('Trapper_Rim', V, T, sherpa, U * 0.6)
    w.fuzz('Trapper_RimFuzz', V, T, sherpa, 'Head', 2400, (0.003, 0.006), 0.0012, 8)
    # turned-up front flap
    tf = np.linspace(-1.0, 1.0, 60); v = np.linspace(0, 1, 16)
    A, Vv = np.meshgrid(tf, v, indexing='ij')
    Y = 1.650 + Vv * (0.070 * np.cos(A / 1.0 * 1.25) ** 0.5)
    R = head_r(A, np.minimum(Y, 1.70)) + 0.031 + 0.004 * np.sin(np.pi * Vv)
    P = np.stack([cen[0] + R * np.sin(A), Y, cen[2] + R * np.cos(A)], -1)
    out = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
    V, T, U = slab(P, out, 0.014); w.rigid_add('Trapper_Front', V, T, sherpa, U)
    V1, T1 = sheet(P); w.fuzz('Trapper_FrontFuzz', V1, T1[:, ::-1], sherpa, 'Head', 2200, (0.003, 0.006), 0.0012, 9)
    # ear flaps (swing on spring bones)
    zc = -2.222
    for sgn, nm in ((1, 'L'), (-1, 'R')):
        y = np.linspace(1.622, 1.455, 36); wv = np.linspace(-1, 1, 21)
        half = np.interp(y, [1.455, 1.462, 1.478, 1.51, 1.56, 1.622], [0.004, 0.022, 0.034, 0.042, 0.052, 0.060])
        xo = np.interp(y, [1.455, 1.50, 1.575, 1.60, 1.622], [0.146, 0.151, 0.148, 0.134, 0.116])
        X = xo[:, None] - 0.020 * wv[None] ** 2
        P = np.stack([cen[0] + sgn * X, np.repeat(y[:, None], 21, 1), zc + half[:, None] * wv[None]], -1)
        outn = np.broadcast_to(np.array([sgn, 0, 0.0]), P.shape)
        ci = w.chain(f'Flap{nm}', 'Head', [(cen[0] + sgn * 0.116, 1.622, zc), (cen[0] + sgn * 0.148, 1.575, zc), (cen[0] + sgn * 0.148, 1.455, zc)],
                     stiff=0.10, damp=0.08, grav=0.3, front=(sgn, 0, 0))
        def put(suffix, V, T, mat, U, N=None):
            w.chain_part(ci, f'Trapper_Flap{nm}{suffix}', V, T, mat, U, np.clip((1.622 - V[:, 1]) / (1.622 - 1.455), 0, 1), N=N)
        V, T, U = slab(P, outn, 0.006); put('', V, T, leather, U * 0.6)
        V, T, U = slab(P - outn * 0.006, outn, 0.005); put('Lining', V, T, sherpa, U)
        edge = np.concatenate([P[:, 0], P[-1, 1:], P[::-1, -1][1:]]) - np.array([sgn * 0.005, 0, 0])
        V, T, U = tube(edge, 0.0085, 0.0085, 12, up=np.array([1.0, 0, 0])); put('Edge', V, T, sherpa, U)
        w.fuzz('tmp', V, T, sherpa, 'Head', 700, (0.004, 0.008), 0.001, 10)
        f = w.out.pop(); put('Fuzz', f['V'], f['T'], sherpa, f['UV'], f['N'])

# ----------------------------------------------------------------- looks
def camel():
    w = Wardrobe('camel', Y_H=0.598, off=0.010)
    coat = M('cm_wool', tex='camel', rough=0.93)
    tn = M('cm_turtle', tex='turtle_cream', rough=0.95)
    scarf = M('cm_scarf', tex='scarf_wine', rough=0.96)
    glove = M('cm_glove', tex='leather_choc', rough=0.45)
    trs = M('cm_trousers', tex='flannel', rough=0.95)
    boot = M('cm_boot', tex='leather_choc', rough=0.34)
    felt = M('cm_felt', tex='felt', rough=0.98)
    band = M('cm_ribbon', color=(0.020, 0.012, 0.010), rough=0.6)
    w.turtleneck(tn, 0.11)
    w.shell_v(coat, 0.24, 'Camel_Coat', y_v=1.12, half=0.72)
    w.strip('Camel_FrontEdge', coat, 0.24, -0.36, 0.016, 0.602, 1.09, lift=0.006)
    w.collar_lapels(coat, 0.24, 1.12, 0.72, w_top=0.042, w_mid=0.056, name='Camel_Lapel', lift=0.006)
    w.fold_collar(coat, 0.24, 0.80, 'Camel_Collar')
    w.sleeves(coat, coat, 0.24, grow=0.011, name='Camel_Sleeves')
    for i, y in enumerate((1.075, 0.955, 0.835)):
        for j, a in enumerate((-0.27, 0.27)):
            w.disc(f'Camel_Button{i}{j}', HORN, a, y, 0.013, 0.010)
    w.pockets(coat, 0.24, yhi=0.765, ylo=0.722, t0=0.55, t1=1.25)
    w.scarf(scarf, y_neck=1.352, ra=0.029, rb=0.027, r_extra=0.015, tails=(), tile=0.10)
    scarf_tail(w, 'Spine2', 'Camel_TailA', 0.20, 1.335, 1.035, 0.058, scarf, 0.3, 0.026)
    scarf_tail(w, 'Spine2', 'Camel_TailB', -0.17, 1.335, 1.105, 0.054, scarf, 2.1, 0.019)
    w.gloves(glove, name='Camel_Gloves')
    w.trousers(trs, 0.12, grow=0.002)
    w.shoes(chelsea(boot, SOLE_D, 'Camel_Boot'))
    fedora(w, felt, band)
    return w

def knit():
    w = Wardrobe('knit', Y_H=0.775, off=0.010)
    cable = M('kn_cable', tex='cable', rough=0.98)
    ribc = M('kn_rib', tex='turtle_cream', rough=0.98)
    tn = M('kn_turtle', tex='scarf_wine', rough=0.96)
    trs = M('kn_cords', tex='cord', rough=0.97)
    boot = M('kn_boot', tex='leather_tan', rough=0.55)
    cuff = M('kn_fur', tex='sherpa', rough=1.0)
    hat = M('kn_beanie', tex='beanie_rust', rough=0.98)
    pom = M('kn_pom', tex='pom_cream', rough=1.0)
    wood = M('kn_toggle', tex='leather_brown', rough=0.3)
    w.turtleneck(tn, 0.09)
    w.shell_v(cable, 0.17, 'Knit_Cardigan', y_v=1.075, half=0.68, bulge=lambda t, y: 0.002 + 0.006 * np.exp(-((y - 0.86) / 0.05) ** 2))
    w.band('Knit_Hem', ribc, 0.09, 0.772, 0.828, lift=0.008, puff=0.004)
    w.strip('Knit_Placket', ribc, 0.09, 0.0, 0.038, 0.80, 1.085, lift=0.010)
    w.collar_lapels(ribc, 0.09, 1.075, 0.68, w_top=0.052, w_mid=0.054, name='Knit_Shawl', lift=0.008, thick=0.012, notch=False)
    w.fold_collar(ribc, 0.09, 0.72, 'Knit_Collar', thick=0.012)
    w.sleeves(cable, ribc, 0.17, grow=0.012, name='Knit_Sleeves')
    for i, y in enumerate((1.045, 0.975, 0.905, 0.835)):
        w.disc(f'Knit_Button{i}', wood, 0.0, y, 0.0115, 0.0135, dome=0.005)
    w.pockets(ribc, 0.09, yhi=0.885, ylo=0.868, t0=0.50, t1=1.15)
    w.trousers(trs, 0.11, grow=0.003)
    w.shoes(chelsea(boot, SOLE_G, 'Knit_Boot', collar=cuff, shaft_h=0.135))
    beanie(w, hat, pom)
    return w

def shearling():
    w = Wardrobe('shearling', Y_H=0.800, off=0.012)
    lth = M('sh_leather', tex='leather_brown', rough=0.52)
    lthd = M('sh_leather_dark', tex='leather_choc', rough=0.45)
    sh = M('sh_sherpa', tex='sherpa', rough=1.0)
    tn = M('sh_turtle', tex='turtle_green', rough=0.96)
    trs = M('sh_denim', tex='denim', rough=0.92)
    w.turtleneck(tn, 0.09)
    w.shell_v(lth, 0.22, 'Shear_Jacket', y_v=1.105, half=0.72, bulge=lambda t, y: 0.009 * np.exp(-((y - 0.90) / 0.06) ** 2))
    w.band('Shear_Hem', sh, 0.09, 0.796, 0.856, lift=0.008, puff=0.009)
    w.strip('Shear_ZipTape', lthd, 0.12, 0.0, 0.030, 0.852, 1.108, lift=0.008)
    w.strip('Shear_Zip', BRASS, 0.05, 0.0, 0.007, 0.852, 1.102, lift=0.0105)
    w.collar_lapels(sh, 0.09, 1.105, 0.72, w_top=0.070, w_mid=0.066, name='Shear_Collar', lift=0.008, thick=0.016)
    for q in (-1, -2):
        o = w.out[q]; w.fuzz(f'Shear_CollarFuzz{-q}', o['V'], o['T'] if q == -2 else o['T'], sh, 'Spine2', 1500, (0.0025, 0.005), 0.0011, 20 - q, o['J'], o['W'])
    w.fold_collar(sh, 0.09, 0.66, 'Shear_BackCollar', width=0.066, drop=0.060, thick=0.018)
    w.sleeves(lth, sh, 0.22, grow=0.014, name='Shear_Sleeves')
    w.pockets(lthd, 0.22, yhi=1.010, ylo=0.968, t0=0.40, t1=0.98)
    for a in (-0.69, 0.69):
        w.disc(f'Shear_Stud{int(a > 0)}', BRASS, a, 0.978, 0.007, 0.010)
    w.band('Shear_HemStrap', lthd, 0.12, 0.858, 0.884, lift=0.006, puff=0.002)
    w.gloves(lth, grow=0.0032, name='Shear_Gloves')
    w.trousers(trs, 0.10, grow=0.003)
    w.shoes(chelsea(lth, SOLE_G, 'Shear_Boot', collar=sh, sole_t=0.034, out_t=0.014, wide=1.07, shaft_h=0.155, shaft_r=0.047))
    trapper(w, lth, sh)
    return w

LOOKS = {'camel': (camel, 'Camel coat + burgundy scarf + fedora'), 'knit': (knit, 'Cable cardigan + pom-pom beanie'),
         'shearling': (shearling, 'Shearling jacket + trapper hat')}

# ----------------------------------------------------------------- glasses
def glasses():
    cx = 0.18; out = []
    frame = M('gl_tortoise', tex='tortoise', rough=0.22)
    lens = M('gl_lens', color=(0.55, 0.70, 0.80), rough=0.03, alpha=0.07)
    pad = M('gl_pad', color=(0.55, 0.36, 0.27), rough=0.2, alpha=0.55)
    add = lambda name, V, T, mat, U: out.append(dict(name=name, V=V, T=T, mat=mat, UV=U))
    y0, z0 = 1.5665, -2.0680; a, b, dx = 0.0330, 0.0262, 0.0570
    for sgn, nm in ((1, 'L'), (-1, 'R')):
        ph = np.linspace(0, 2 * np.pi, 97)
        c, s = np.cos(ph), np.sin(ph); e = 2 / 2.35
        px = a * np.sign(c) * np.abs(c) ** e * (1 + 0.045 * s); py = b * np.sign(s) * np.abs(s) ** e
        def zz(x): return z0 - 0.0045 * np.clip(sgn * x / a, 0, 1) ** 2
        path = np.stack([cx + sgn * dx + px, y0 + py, zz(px)], 1)
        V, T, U = tube(path, 0.0031, 0.0029, 12, up=np.array([0, 0, 1.0])); add(f'Glasses_Rim{nm}', V, T, frame, U)
        k = np.linspace(0.001, 1, 10)
        X = cx + sgn * dx + px[None] * k[:, None]; Y = y0 + py[None] * k[:, None]
        Z = zz(px[None] * k[:, None]) + 0.0022 * (1 - k[:, None] ** 2)
        P = np.stack([X, Y, Z], -1); V, T = sheet(P); add(f'Glasses_Lens{nm}', V, T, lens, surf_uv(P, 0.05))
        # end piece + hinge
        ex = dx + a
        endp = spline([(cx + sgn * (ex - 0.003), y0 + 0.012, zz(sgn * a)), (cx + sgn * (ex + 0.006), y0 + 0.014, z0 - 0.007), (cx + sgn * (ex + 0.008), y0 + 0.014, z0 - 0.015)], 8)
        V, T, U = tube(endp, 0.0032, 0.0040, 10, cap=True); add(f'Glasses_End{nm}', V, T, frame, U)
        V, T, U = tube([(cx + sgn * (ex + 0.0112), y0 + 0.0140, z0 - 0.0075), (cx + sgn * (ex + 0.0112), y0 + 0.0140, z0 - 0.0135)], 0.0016, 0.0016, 8, cap=True)
        add(f'Glasses_Hinge{nm}', V, T, BRASS, U)
        temple = spline([(cx + sgn * (ex + 0.008), y0 + 0.014, z0 - 0.014), (cx + sgn * 0.1085, 1.5815, -2.112), (cx + sgn * 0.1190, 1.5825, -2.160),
                         (cx + sgn * 0.1225, 1.5838, -2.200), (cx + sgn * 0.1195, 1.5835, -2.224), (cx + sgn * 0.1175, 1.5730, -2.240),
                         (cx + sgn * 0.1155, 1.5520, -2.250), (cx + sgn * 0.1130, 1.5350, -2.251)], 14)
        u = np.linspace(0, 1, len(temple))
        V, T, U = tube(temple, np.interp(u, [0, .5, 1], [.0019, .0018, .0030]), np.interp(u, [0, .5, 1], [.0040, .0027, .0030]), 10, cap=True)
        add(f'Glasses_Temple{nm}', V, T, frame, U)
        # nose pad and its arm
        pc = np.array([cx + sgn * 0.0150, 1.5600, -2.0838])
        a_ = np.linspace(0, 2 * np.pi, 17); b_ = np.linspace(0.05, np.pi - 0.05, 10); A, B = np.meshgrid(a_, b_, indexing='ij')
        P = pc + np.stack([0.0027 * np.sin(B) * np.cos(A), 0.0056 * np.cos(B), 0.0018 * np.sin(B) * np.sin(A)], -1)
        V, T = sheet(P); add(f'Glasses_Pad{nm}', V, T, pad, surf_uv(P, 0.02))
        arm = spline([(cx + sgn * (dx - a + 0.002), 1.570, z0), (cx + sgn * 0.019, 1.5640, -2.0765), pc + (0, 0, 0.0018)], 8)
        V, T, U = tube(arm, 0.0008, 0.0008, 6); add(f'Glasses_PadArm{nm}', V, T, BRASS, U)
    bi = dx - a + 0.0012
    bridge = spline([(cx - bi, 1.5785, z0), (cx - 0.013, 1.5875, z0 - 0.0035), (cx, 1.5898, z0 - 0.0045), (cx + 0.013, 1.5875, z0 - 0.0035), (cx + bi, 1.5785, z0)], 10)
    V, T, U = tube(bridge, 0.0030, 0.0027, 10, up=np.array([0, 0, 1.0])); add('Glasses_Bridge', V, T, frame, U)
    return out
