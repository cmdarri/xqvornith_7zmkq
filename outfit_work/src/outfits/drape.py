"""XPBD cloth drape (numba) on static seated colliders. The legs are static in all 7 clips, so one settled drape per garment."""
import numpy as np, numba
from base import *

@numba.njit(cache=True)
def _solve(x, invm, ci, cj, rest, comp, compc, caps, capr, boxC, boxR, boxLo, boxHi, floor, margin, frames, nsub, niter, damping, friction):
    n = x.shape[0]; m = ci.shape[0]; dt = (1.0 / 30) / nsub
    v = np.zeros_like(x); p = x.copy(); lam = np.zeros(m)
    con = np.zeros(n, np.uint8); nr = np.zeros((n, 3))
    for f in range(frames):
        dk = np.exp(-damping * (1.0 + 3.0 * f / frames) * dt)
        for s in range(nsub):
            for i in range(n):
                con[i] = 0
                if invm[i] > 0:
                    v[i, 1] -= 9.81 * dt
                    for a in range(3):
                        v[i, a] *= dk; p[i, a] = x[i, a] + v[i, a] * dt
                else:
                    for a in range(3): p[i, a] = x[i, a]
            for k in range(m): lam[k] = 0.0
            for it in range(niter):
                for k in range(m):
                    i = ci[k]; j = cj[k]; wi = invm[i]; wj = invm[j]; ws = wi + wj
                    if ws == 0: continue
                    dx = p[i, 0] - p[j, 0]; dy = p[i, 1] - p[j, 1]; dz = p[i, 2] - p[j, 2]
                    l = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
                    C = l - rest[k]
                    al = comp[k] if C > 0 else compc[k]
                    at = al / (dt * dt)
                    dl = (-C - at * lam[k]) / (ws + at); lam[k] += dl
                    q = dl / l
                    p[i, 0] += wi * q * dx; p[i, 1] += wi * q * dy; p[i, 2] += wi * q * dz
                    p[j, 0] -= wj * q * dx; p[j, 1] -= wj * q * dy; p[j, 2] -= wj * q * dz
                for i in range(n):
                    if invm[i] == 0: continue
                    for c in range(capr.shape[0]):
                        ax = caps[c, 3] - caps[c, 0]; ay = caps[c, 4] - caps[c, 1]; az = caps[c, 5] - caps[c, 2]
                        t = ((p[i, 0] - caps[c, 0]) * ax + (p[i, 1] - caps[c, 1]) * ay + (p[i, 2] - caps[c, 2]) * az) / (ax * ax + ay * ay + az * az + 1e-12)
                        t = min(1.0, max(0.0, t))
                        qx = caps[c, 0] + t * ax; qy = caps[c, 1] + t * ay; qz = caps[c, 2] + t * az
                        dx = p[i, 0] - qx; dy = p[i, 1] - qy; dz = p[i, 2] - qz
                        d = np.sqrt(dx * dx + dy * dy + dz * dz); R = capr[c] + margin[i]
                        if d < R and d > 1e-9:
                            p[i, 0] = qx + dx / d * R; p[i, 1] = qy + dy / d * R; p[i, 2] = qz + dz / d * R
                            con[i] = 1; nr[i, 0] = dx / d; nr[i, 1] = dy / d; nr[i, 2] = dz / d
                    for b in range(boxC.shape[0]):
                        rx = p[i, 0] - boxC[b, 0]; ry = p[i, 1] - boxC[b, 1]; rz = p[i, 2] - boxC[b, 2]
                        inside = True; best = 1e9; bax = 0; bs = 1.0
                        loc0 = 0.0; loc1 = 0.0; loc2 = 0.0
                        for a in range(3):
                            l = rx * boxR[b, 0, a] + ry * boxR[b, 1, a] + rz * boxR[b, 2, a]
                            if a == 0: loc0 = l
                            elif a == 1: loc1 = l
                            else: loc2 = l
                            lo = boxLo[b, a] - margin[i]; hi = boxHi[b, a] + margin[i]
                            if l <= lo or l >= hi: inside = False
                            else:
                                if l - lo < best: best = l - lo; bax = a; bs = -1.0
                                if hi - l < best: best = hi - l; bax = a; bs = 1.0
                        if inside:
                            for a in range(3):
                                p[i, a] += bs * best * boxR[b, a, bax]; nr[i, a] = bs * boxR[b, a, bax]
                            con[i] = 1
                    fl = floor + margin[i] * 0.5
                    if p[i, 1] < fl:
                        p[i, 1] = fl; con[i] = 1; nr[i, 0] = 0; nr[i, 1] = 1; nr[i, 2] = 0
            for i in range(n):
                if invm[i] > 0:
                    vx = (p[i, 0] - x[i, 0]) / dt; vy = (p[i, 1] - x[i, 1]) / dt; vz = (p[i, 2] - x[i, 2]) / dt
                    if con[i]:
                        vn = vx * nr[i, 0] + vy * nr[i, 1] + vz * nr[i, 2]
                        tx = vx - vn * nr[i, 0]; ty = vy - vn * nr[i, 1]; tz = vz - vn * nr[i, 2]
                        vn = min(max(vn, 0.0), 0.2)
                        vx = tx * (1 - friction) + vn * nr[i, 0]; vy = ty * (1 - friction) + vn * nr[i, 1]; vz = tz * (1 - friction) + vn * nr[i, 2]
                    sp = np.sqrt(vx * vx + vy * vy + vz * vz)
                    if sp > 2.0: vx *= 2.0 / sp; vy *= 2.0 / sp; vz *= 2.0 / sp
                    v[i, 0] = vx; v[i, 1] = vy; v[i, 2] = vz
                    for a in range(3): x[i, a] = p[i, a]
    return x


RAD = {
    'husband': dict(thigh=0.080, shin=0.060, foot=0.056, toe=0.046, pelvis=0.088, waist=0.098, hand=0.0),
    'wife':    dict(thigh=0.073, shin=0.054, foot=0.050, toe=0.042, pelvis=0.082, waist=0.092, hand=0.0),
}

def colliders(ch, backrest=True):
    R = RAD[ch.who]
    names = ['Hips', 'Spine', 'Spine1', 'Spine2'] + [s + n for s in ('Left', 'Right') for n in ('UpLeg', 'Leg', 'Foot', 'ToeBase', 'Toe_End')]
    P = ch.joints_at(names)
    caps = []; rr = []
    def add(a, b, r): caps.append(np.concatenate([a, b])); rr.append(r)
    for sd in ('Left', 'Right'):
        add(P[sd + 'UpLeg'], P[sd + 'Leg'], R['thigh']); add(P[sd + 'Leg'], P[sd + 'Foot'], R['shin'])
        add(P[sd + 'Foot'], P[sd + 'ToeBase'], R['foot']); add(P[sd + 'ToeBase'], P[sd + 'Toe_End'], R['toe'])
    add(P['LeftUpLeg'], P['RightUpLeg'], R['pelvis'])
    mu = (P['LeftUpLeg'] + P['RightUpLeg']) / 2; add(mu, mu + 0.78 * ((P['LeftLeg'] + P['RightLeg']) / 2 - mu), R['thigh'] + 0.002)
    add(P['Hips'], P['Spine2'], R['waist'])
    c, yaw = CHAIR[ch.who]; th = np.radians(yaw)
    Rm = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])
    bc = [c]; bR = [Rm]; lo = [np.array([-0.224, 0.0, -0.214])]; hi = [np.array([0.224, 0.53, 0.214])]
    if backrest:
        bc.append(c); bR.append(Rm); lo.append(np.array([-0.226, 0.53, -0.230])); hi.append(np.array([0.226, 1.02, -0.160]))
    return (np.array(caps), np.array(rr), np.array(bc, float), np.array(bR), np.array(lo), np.array(hi))

def mesh_constraints(X, tris, stretch=1e-8, compress=2e-7, bend=4e-6):
    """edge + bending (opposite-vertex) constraints of a triangle mesh"""
    from collections import defaultdict
    opp = defaultdict(list)
    for a, b, c in tris:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            opp[(min(i, j), max(i, j))].append(k)
    ci = []; cj = []; comp = []; compc = []
    for (i, j), ks in opp.items():
        ci.append(i); cj.append(j); comp.append(stretch); compc.append(compress)
        if len(ks) == 2 and ks[0] != ks[1]:
            ci.append(ks[0]); cj.append(ks[1]); comp.append(bend); compc.append(bend)
    ci = np.array(ci); cj = np.array(cj)
    return ci, cj, np.linalg.norm(X[ci] - X[cj], axis=1), np.array(comp), np.array(compc)

def grid_constraints(X, C, R, wrap, stretch=1e-9, hstretch=5e-8, hcompress=4e-6, shear=4e-7, bend_v=2e-5, bend_h=2e-5):
    ci = []; cj = []; comp = []; compc = []
    idx = lambda c, r: (c % C) * R + r
    def add(i, j, a, b): ci.append(i); cj.append(j); comp.append(a); compc.append(b)
    for c in range(C):
        for r in range(R):
            cn = wrap or c + 1 < C
            if r + 1 < R: add(idx(c, r), idx(c, r + 1), stretch, stretch * 20)
            if cn: add(idx(c, r), idx(c + 1, r), hstretch, hcompress)
            if cn and r + 1 < R:
                add(idx(c, r), idx(c + 1, r + 1), shear, shear * 10); add(idx(c + 1, r), idx(c, r + 1), shear, shear * 10)
            if r + 2 < R: add(idx(c, r), idx(c, r + 2), bend_v, bend_v)
            if wrap or c + 2 < C: add(idx(c, r), idx(c + 2, r), bend_h, bend_h)
    ci = np.array(ci); cj = np.array(cj)
    return ci, cj, np.linalg.norm(X[ci] - X[cj], axis=1), np.array(comp), np.array(compc)

def settle(ch, X0, pinned, cons, margin=0.010, frames=150, nsub=10, niter=6, damping=2.0, friction=0.12, backrest=True, extra_caps=None):
    caps, rr, bc, bR, lo, hi = colliders(ch, backrest)
    if extra_caps:
        caps = np.concatenate([caps, np.array([np.concatenate([a, b]) for a, b, _ in extra_caps])]); rr = np.concatenate([rr, [r for _, _, r in extra_caps]])
    invm = np.where(pinned, 0.0, 1.0)
    mg = np.broadcast_to(np.asarray(margin, float), (len(X0),)).copy()
    ci, cj, rest, comp, compc = cons
    return _solve(X0.copy(), invm, ci, cj, rest, comp, compc, caps, rr, bc, bR, lo, hi, 0.006, mg, frames, nsub, niter, damping, friction)
