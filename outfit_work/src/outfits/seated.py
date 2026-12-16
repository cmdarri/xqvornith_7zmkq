"""Seated drape surface for skirts / coat skirts / parka hems: taut-string drape over the lap, knees and seat,
then gravity folds and a short XPBD relax. Any standing vertex (IBM space) can be mapped onto the result."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates
from base import *
from drape import RAD, colliders, grid_constraints, settle
from geo import smoothstep

def upper_hull(x, y):
    h = []
    for p in zip(x, y):
        while len(h) >= 2:
            (ax, ay), (bx, by) = h[-2], h[-1]
            if (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0: h.pop()
            else: break
        h.append(p)
    return np.array(h)

class Drape:
    def __init__(s, ch, prof, y_w, y_h, floor_hem=None, margin=0.014, C=144, R=72, fold_n=13, fold_amp=0.022, relax=40, foot_r=0.062, smooth=4.0):
        s.smooth = smooth
        s.ch = ch; s.y_w, s.y_h = y_w, y_h; s.C, s.R = C, R
        hip = ch.bp('Hips'); s.cx, s.cz = hip[0], hip[2]
        th = np.linspace(0, 2 * np.pi, C, endpoint=False); s.th = th
        yy = np.linspace(y_w, y_h, R); s.yy = yy
        rad = prof(th[:, None], yy[None, :])
        P = np.zeros((C, R, 3))
        P[..., 0] = s.cx + rad * np.sin(th)[:, None]; P[..., 2] = s.cz + rad * np.cos(th)[:, None]; P[..., 1] = yy[None]
        s.P = P; s.rad = rad
        J, W = ch.rigid(C, 'Hips'); ring = ch.to_world(P[:, 0], J, W)
        names = [a + b for a in ('Left', 'Right') for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase', 'Toe_End')]
        Q = ch.joints_at(names + ['Hips'])
        r = RAD[ch.who]
        caps = []
        for sd in ('Left', 'Right'):
            caps += [(Q[sd + 'UpLeg'], Q[sd + 'Leg'], r['thigh']), (Q[sd + 'Leg'], Q[sd + 'Foot'], r['shin']),
                     (Q[sd + 'Foot'], Q[sd + 'ToeBase'], foot_r), (Q[sd + 'ToeBase'], Q[sd + 'Toe_End'], foot_r * 0.85)]
        caps += [(Q['LeftUpLeg'], Q['RightUpLeg'], r['pelvis']), ((Q['LeftUpLeg'] + Q['RightUpLeg']) / 2, 0.11 * (Q['LeftUpLeg'] + Q['RightUpLeg']) + 0.39 * (Q['LeftLeg'] + Q['RightLeg']), r['thigh'] - 0.004)]
        cc, yaw = CHAIR[ch.who]; a = np.radians(yaw)
        Rm = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        def height(px, pz):
            h = np.full(px.shape, -1.0)
            for A, B, rr in caps:
                for t in np.linspace(0, 1, 32):
                    q = A + t * (B - A); d2 = (px - q[0]) ** 2 + (pz - q[2]) ** 2; R2 = (rr + margin) ** 2
                    ok = d2 < R2; h[ok] = np.maximum(h[ok], q[1] + np.sqrt(R2 - d2[ok]))
            loc = np.stack([px - cc[0], np.zeros_like(px), pz - cc[2]], -1) @ Rm
            dx = np.maximum(np.abs(loc[..., 0]) - 0.195, 0); dz = np.maximum(np.abs(loc[..., 2]) - 0.185, 0)
            dd = np.hypot(dx, dz); Re = 0.03 + margin; seat = dd < Re
            h[seat] = np.maximum(h[seat], 0.50 + np.sqrt(Re ** 2 - dd[seat] ** 2))
            return h
        o = Q['Hips'].copy(); o += ch.fwd * 0.03; o[1] = 0
        s.o = o
        sarc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]
        S = np.zeros((C, R, 3))
        for c in range(C):
            v = ring[c] - o; y0 = v[1]; v[1] = 0; r0 = np.linalg.norm(v); u = v / r0
            rho = np.linspace(r0, r0 + 1.0, 400)
            px, pz = o[0] + u[0] * rho, o[2] + u[2] * rho
            h = height(px, pz)
            loc = np.stack([px - cc[0], np.zeros_like(px), pz - cc[2]], -1) @ Rm
            behind = (loc[:, 2] < -0.150) & (np.abs(loc[:, 0]) < 0.235)
            rb = rho[behind.argmax()] if behind.any() else 1e9
            solid = (h > 0.02) & (rho < rb)
            fl = floor_hem if floor_hem is not None else 0.02
            re_ = rho[solid].max() if solid.any() else r0 + 0.01
            m = solid & (rho > r0 + 1e-4)
            xs = np.r_[r0, rho[m], re_ + 0.012]; ys = np.r_[y0, h[m], fl]
            H = upper_hull(xs, ys)
            if rb < 1e8 and re_ > rb - 0.02:          # column runs into the backrest: stop on the seat
                H = H[:-1] if len(H) > 2 else H
            seg = np.linalg.norm(np.diff(H, axis=0), axis=1); L = np.r_[0, np.cumsum(seg)]
            if floor_hem is not None: sr = sarc / sarc[-1] * L[-1]
            else: sr = np.minimum(sarc, L[-1] - 1e-4)
            if L[-1] < sarc[-1] and floor_hem is None:
                sr = sarc * min(1.0, L[-1] / sarc[-1])
            rr_ = np.interp(sr, L, H[:, 0]); y_ = np.interp(sr, L, H[:, 1])
            S[c, :, 0] = o[0] + u[0] * rr_; S[c, :, 2] = o[2] + u[2] * rr_; S[c, :, 1] = y_
        S = gaussian_filter1d(S, s.smooth, axis=0, mode='wrap'); S = gaussian_filter1d(S, 1.0, axis=1, mode='nearest')
        S[:, 0] = ring
        # keep the smoothed sheet above the lap / seat
        hh = height(S[..., 0], S[..., 2]); top = (S[..., 1] < hh) & (S[..., 1] > hh - 0.06)
        S[..., 1] = np.where(top, hh, S[..., 1])
        # gravity folds where the cloth hangs, small wrinkles where it lies on the lap
        N = s._normals(S)
        d = S[:, 1:] - S[:, :-1]; steep = np.abs(d[..., 1]) / (np.linalg.norm(d, axis=-1) + 1e-9)
        steep = np.concatenate([steep[:, :1], steep], 1)
        steep = gaussian_filter1d(gaussian_filter1d(steep, 3, axis=1, mode='nearest'), 4, axis=0, mode='wrap')
        t = np.linspace(0, 1, R)[None, :]
        wave = 0.5 + 0.5 * (0.75 * np.cos(fold_n * th + 0.6) + 0.25 * np.cos((fold_n * 2 - 3) * th + 2.1))
        amp = fold_amp * smoothstep((steep - 0.45) / 0.45) * smoothstep(t / 0.5) + 0.004 * smoothstep(t / 0.15)
        S = S + N * (amp * wave[:, None])[..., None]
        if relax:
            X = S.reshape(-1, 3)
            cons = grid_constraints(X, C, R, True, bend_v=6e-6, bend_h=6e-6)
            pinned = (np.arange(C * R) % R) < 2
            S = settle(ch, X, pinned, cons, margin=margin * 0.8, frames=relax, nsub=6, niter=5, damping=6.0, friction=0.5, backrest=False).reshape(C, R, 3)
        S[..., 1] = np.maximum(S[..., 1], 0.012)
        s.S = S; s.SN = s._normals(S)
    def _normals(s, S):
        du = np.roll(S, -1, 0) - np.roll(S, 1, 0); dv = np.gradient(S, axis=1)
        n = np.cross(du, dv); n /= (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)
        out = S - np.array([s.o[0], 0, s.o[2]])
        sign = np.sign(np.sum((n * out).sum(-1)[:, :s.R // 3]))
        return n * (sign if sign else 1)
    def params(s, V):
        th = np.mod(np.arctan2(V[:, 0] - s.cx, V[:, 2] - s.cz), 2 * np.pi)
        fc = th / (2 * np.pi) * s.C
        fr = np.clip((s.y_w - V[:, 1]) / (s.y_w - s.y_h), 0, 1) * (s.R - 1)
        return fc, fr
    def sample(s, A, fc, fr):
        pad = np.concatenate([A, A[:1]], 0)
        return np.stack([map_coordinates(pad[..., k], [fc, fr], order=1) for k in range(3)], 1)
    def map(s, V, offset=None):
        """standing IBM verts below y_w -> seated world positions, keeping their distance off the reference surface"""
        fc, fr = s.params(V)
        if offset is None:
            r = np.hypot(V[:, 0] - s.cx, V[:, 2] - s.cz)
            ref = map_coordinates(np.concatenate([s.rad, s.rad[:1]], 0), [fc, fr], order=1)
            offset = r - ref
        p = s.sample(s.S, fc, fr); n = s.sample(s.SN, fc, fr); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        return p + n * offset[:, None]
    def seated(s, V, J, W, offset=None, ramp=0.035):
        """full seated world positions: skinned above the waist, draped below, smooth join"""
        up = s.ch.to_world(V, J, W); dn = s.map(V, offset)
        w = smoothstep((s.y_w - V[:, 1]) / ramp)
        return up * (1 - w)[:, None] + dn * w[:, None]
