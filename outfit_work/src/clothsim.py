"""XPBD cloth on a circular grid (C chains around, R rows down) with capsule / box / floor colliders."""
import numpy as np

class CircularCloth:
    def __init__(s, rest, pin_rows=1, *, stretch_h=2e-6, shear=5e-6, bend_v=2e-3, bend_h=2e-3,
                 pin_compliance=2e-4, wrap=True, hang_stiff=0.0, h_ratio=1.0):
        """rest: (C,R,3) world rest positions. Row 0..pin_rows-1 are attached (soft) to kinematic targets."""
        C, R, _ = rest.shape
        s.C, s.R = C, R; s.n = C * R
        s.rest = rest.reshape(-1, 3).copy()
        s.pin_rows = pin_rows
        s.pinned = np.array([(i % R) < pin_rows for i in range(s.n)])
        s.pin_idx = np.where(s.pinned)[0]
        s.w = np.ones(s.n)
        idx = lambda c, r: (c % C) * R + r
        cons = []   # (i,j,rest,compliance,mode) mode: 0 bilateral, 1 stretch-only, 2 compress-only
        def add(i, j, comp, mode, ratio=1.0):
            L = np.linalg.norm(s.rest[i] - s.rest[j]) * ratio; cons.append((i, j, L, comp, mode))
        for c in range(C):
            for r in range(R):
                if r + 1 < R: add(idx(c, r), idx(c, r + 1), 0.0, 0)                       # vertical (inextensible)
                add(idx(c, r), idx(c + 1, r), stretch_h, 1, h_ratio if r >= pin_rows else 1.0)   # horizontal stretch-only
                if r + 1 < R:
                    add(idx(c, r), idx(c + 1, r + 1), shear, 1, h_ratio)
                    add(idx(c + 1, r), idx(c, r + 1), shear, 1, h_ratio)
                if r + 2 < R: add(idx(c, r), idx(c, r + 2), bend_v, 2)                     # bending (anti-fold)
                add(idx(c, r), idx(c + 2, r), bend_h, 2)
        s.cons = cons
        # drop constraints between two pinned rows? keep (ring shape)
        ci = np.array([x[0] for x in cons]); cj = np.array([x[1] for x in cons])
        s.L = np.array([x[2] for x in cons]); s.alpha = np.array([x[3] for x in cons]); s.mode = np.array([x[4] for x in cons])
        # graph colouring
        color = -np.ones(len(cons), int); used = [set() for _ in range(s.n)]
        for k in range(len(cons)):
            forb = used[ci[k]] | used[cj[k]]
            c0 = 0
            while c0 in forb: c0 += 1
            color[k] = c0; used[ci[k]].add(c0); used[cj[k]].add(c0)
        s.groups = []
        for c0 in range(color.max() + 1):
            sel = np.where(color == c0)[0]
            s.groups.append((ci[sel], cj[sel], s.L[sel], s.alpha[sel], s.mode[sel]))
        s.pin_compliance = pin_compliance

    def init_state(s, x0):
        s.x = x0.reshape(-1, 3).copy(); s.v = np.zeros_like(s.x)

    def step(s, dt, targets, colliders, *, iters=5, gravity=(0, -9.81, 0), damping=1.2, friction=0.35, margin=0.012,
             pin_alpha_scale=1.0, wind=None):
        """targets: (n_pin,3) kinematic targets for pinned particles (order of s.pin_idx).
        colliders: object with .resolve(p, margin) -> contact mask"""
        g = np.array(gravity)
        s.v += g * dt
        s.v *= np.exp(-damping * dt)
        p = s.x + s.v * dt
        lam = [np.zeros(len(gr[0])) for gr in s.groups]
        lam_pin = np.zeros(len(s.pin_idx))
        a_pin = s.pin_compliance * pin_alpha_scale / (dt * dt)
        contact = np.zeros(s.n, bool)
        for it in range(iters):
            for gi, (i, j, L, al, mode) in enumerate(s.groups):
                d = p[i] - p[j]; l = np.linalg.norm(d, axis=1) + 1e-12
                Cc = l - L
                act = np.where(mode == 0, True, np.where(mode == 1, Cc > 0, Cc < 0))
                a_t = al / (dt * dt)
                dl = (-Cc - a_t * lam[gi]) / (2.0 + a_t)
                dl = np.where(act, dl, 0.0)
                lam[gi] += dl
                corr = (dl / l)[:, None] * d
                p[i] += corr; p[j] -= corr
            # pin attachment
            pi = s.pin_idx
            d = p[pi] - targets; l = np.linalg.norm(d, axis=1) + 1e-12
            dl = (-l - a_pin * lam_pin) / (1.0 + a_pin)
            lam_pin += dl
            p[pi] += (dl / l)[:, None] * d
            m_ = colliders.resolve(p, margin)
            contact |= m_
            nrm_last = np.where(m_[:, None], colliders.normals, nrm_last) if it else colliders.normals.copy()
        vnew = (p - s.x) / dt
        if contact.any():
            n_ = nrm_last; vn = np.sum(vnew * n_, 1)
            inward = contact & (vn < 0)
            vnew[inward] -= vn[inward, None] * n_[inward]                       # inelastic: kill inward normal velocity
            vt = vnew - np.sum(vnew * n_, 1)[:, None] * n_
            vnew[contact] -= friction * vt[contact]                             # tangential friction
            vn2 = np.sum(vnew * n_, 1)
            out = contact & (vn2 > 0.25)                                         # no catapulting out of colliders
            vnew[out] -= (vn2[out] - 0.25)[:, None] * n_[out]
        sp = np.linalg.norm(vnew, axis=1)
        fast = sp > 3.0
        if fast.any(): vnew[fast] *= (3.0 / sp[fast])[:, None]
        s.v = vnew; s.x = p


class Colliders:
    def __init__(s):
        s.caps = []       # (A,B,r)
        s.boxes = []      # (min,max)  solid; particles pushed out along least-penetration axis
        s.floor = None
    def set_caps(s, caps): s.caps = caps
    def resolve(s, p, margin):
        contact = np.zeros(len(p), bool)
        s.normals = np.zeros_like(p)
        for A, B, r in s.caps:
            AB = B - A; ab2 = AB @ AB + 1e-12
            t = np.clip(((p - A) @ AB) / ab2, 0, 1)
            q = A + t[:, None] * AB
            d = p - q; dist = np.linalg.norm(d, axis=1)
            R = r + margin
            m = dist < R
            if m.any():
                dd = d[m]; dm = dist[m]
                bad = dm < 1e-6
                if bad.any(): dd[bad] = np.array([0, 1.0, 0]); dm[bad] = 1.0
                nn = dd / dm[:, None]
                p[m] = q[m] + nn * R
                s.normals[m] = nn
                contact |= m
        for bx in s.boxes:
            if len(bx) == 2: c = np.zeros(3); Rm = np.eye(3); lo, hi = bx
            else: c, Rm, lo, hi = bx
            lo2 = lo - margin; hi2 = hi + margin
            loc = (p - c) @ Rm                       # world -> box local (row vectors)
            inside = np.all((loc > lo2) & (loc < hi2), axis=1)
            if inside.any():
                pi = loc[inside]
                dlo = pi - lo2; dhi = hi2 - pi
                pen = np.concatenate([dlo, dhi], 1)
                k = pen.argmin(1)
                nb = np.zeros_like(pi)
                for ax in range(3):
                    mlo = k == ax; mhi = k == ax + 3
                    pi[mlo, ax] = lo2[ax]; pi[mhi, ax] = hi2[ax]
                    nb[mlo, ax] = -1; nb[mhi, ax] = 1
                p[inside] = c + pi @ Rm.T
                nrm = s.normals[inside]; nrm[:] = nb @ Rm.T; s.normals[inside] = nrm
                contact |= inside
        if s.floor is not None:
            m = p[:, 1] < s.floor + margin * 0.5
            p[m, 1] = s.floor + margin * 0.5; contact |= m; s.normals[m] = np.array([0, 1.0, 0])
        return contact
