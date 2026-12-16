"""Drive a CircularCloth with the real clip poses and bake the result into bone TRS."""
import numpy as np, pickle
from rig import *
from clothsim import *

FPS = 24
EXTRA_JOINTS = ['LeftHandMiddle1', 'LeftHandMiddle4', 'RightHandMiddle1', 'RightHandMiddle4']

# collision radii (before garment margin). measured from trousers/sleeve meshes
RADII = {
    'husband': dict(thigh=0.082, shin=0.062, foot=0.060, toe=0.050, arm=0.050, fore=0.045, hand=0.040, waist=0.100, pelvis=0.085),
    'wife':    dict(thigh=0.078, shin=0.058, foot=0.058, toe=0.048, arm=0.046, fore=0.042, hand=0.038, waist=0.095, pelvis=0.080),
}
USE_ARMS = False
CHAIR_SHIFT = {'husband': 0.0, 'wife': 0.98}
FLOOR_Y = 0.012

CHAIR = {'husband': (np.array([-0.31, 0, -2.14]), 14.0), 'wife': (np.array([0.67, 0, -2.14]), -14.0)}
def scene_colliders(who, backrest=False):
    col = Colliders(); col.floor = FLOOR_Y
    c, yaw = CHAIR[who]; th = np.radians(yaw)
    Rm = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])
    col.boxes.append((c, Rm, np.array([-0.224, 0.0, -0.214]), np.array([0.224, 0.53, 0.214])))   # seat + cushion
    if backrest:
        col.boxes.append((c, Rm, np.array([-0.226, 0.53, -0.214]), np.array([0.226, 1.02, -0.160])))
    return col

def body_caps(ch, W, who, extra=None):
    """capsules (A,B,r) from joint world matrices W (dict node->4x4)"""
    R = RADII[who]
    P = lambda n: W[ch.jn(n)][:3, 3]
    caps = []
    for side in ('Left', 'Right'):
        caps.append((P(side + 'UpLeg'), P(side + 'Leg'), R['thigh']))
        caps.append((P(side + 'Leg'), P(side + 'Foot'), R['shin']))
        caps.append((P(side + 'Foot'), P(side + 'ToeBase'), R['foot']))
        caps.append((P(side + 'ToeBase'), P(side + 'Toe_End'), R['toe']))
        if USE_ARMS:
            caps.append((P(side + 'Arm'), P(side + 'ForeArm'), R['arm']))
            caps.append((P(side + 'ForeArm'), P(side + 'Hand'), R['fore']))
            caps.append((P(side + 'Hand'), P(side + 'HandMiddle4'), R['hand']))
    caps.append((P('LeftUpLeg'), P('RightUpLeg'), R['pelvis']))
    # lap bridge: fills the gap between the thighs so cloth lies across both
    caps.append(((P('LeftUpLeg') + P('RightUpLeg')) / 2, (P('LeftLeg') + P('RightLeg')) / 2, R['thigh'] + 0.004))
    caps.append((P('Hips'), P('Spine1'), R['waist']))
    if extra: caps += extra
    return caps

def pose_worlds(ch, anim, t, alpha):
    names = BODY_JOINTS + EXTRA_JOINTS
    return ch.joint_world(anim, t, names, blend=alpha)

def build_schedule(anim, tween=1.4, settle=1.0, cycles=3):
    """list of (clip_time, alpha) per frame at 24 fps"""
    t0 = 1.0 / FPS
    D = anim.duration
    sched = []
    nt = int(tween * FPS)
    for k in range(nt):
        a = (k + 1) / nt; a = a * a * (3 - 2 * a)
        sched.append((t0, a))
    for k in range(int(settle * FPS)): sched.append((t0, 1.0))
    N = int(round(D * FPS))
    for cyc in range(cycles):
        for k in range(1, N + 1):
            sched.append((k / FPS, 1.0))
    return sched, N

def drape_init(ch, cloth, pin_pos0, W0, front_drop_deg=-8.0):
    """feasible start: chains parallel (ring spacing preserved): forward over the lap at the front, down at the sides,
    backward over the seat at the back"""
    C, R = cloth.C, cloth.R
    Hw = W0[ch.jn('Hips')]
    center = Hw[:3, 3].copy()
    fwd = Hw[:3, :3] @ np.array([0, 0, 1.0]); fwd[1] = 0; fwd /= np.linalg.norm(fwd)
    X = np.zeros((C, R, 3)); X[:, 0] = pin_pos0
    rest = cloth.rest.reshape(C, R, 3)
    dr = np.radians(front_drop_deg)
    f_dir = np.cos(dr) * fwd + np.sin(dr) * np.array([0, 1.0, 0])
    b_dir = np.cos(dr) * (-fwd) + np.sin(dr) * np.array([0, 1.0, 0])
    down = np.array([0, -1.0, 0])
    sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for c in range(C):
        u = pin_pos0[c] - center; u[1] = 0; u /= np.linalg.norm(u) + 1e-9
        uf = u @ fwd
        wf = sm((uf - 0.15) / 0.6); wb = sm((-uf - 0.15) / 0.6)
        d = wf * f_dir + wb * b_dir + (1 - wf - wb) * down
        d /= np.linalg.norm(d)
        for r in range(1, R):
            L = np.linalg.norm(rest[c, r] - rest[c, r - 1])
            X[c, r] = X[c, r - 1] + L * d
    return X

def simulate(ch, who, anim, cloth, pin_bone, pin_local, *, margin=0.012, sub=8, iters=5, cycles=3,
             tween=1.4, settle=1.0, damping=1.2, friction=0.03, pin_alpha_scale=1.0, extra_caps_fn=None,
             pin_row_bones=None, verbose=False, init='rest', waist_r=None, backrest=False, debug_all=None):
    """returns pos (N+1,C,R,3) world positions for one loop cycle (frames 0..N, closure-blended) and hips world mats"""
    sched, N = build_schedule(anim, tween, settle, cycles)
    col = scene_colliders(who, backrest)
    rest_w = ch.Wrest
    # frame 0 (standing rest pose): initial cloth = node rest world positions
    if waist_r is not None: RADII[who]['waist'] = waist_r
    x0 = cloth.rest.copy()
    cloth.init_state(x0)
    prev_caps = None; prev_pin = None
    frames_pos = []
    W_prev = ch.joint_world(None, 0, BODY_JOINTS + EXTRA_JOINTS)
    caps_prev = body_caps(ch, W_prev, who, extra_caps_fn(W_prev) if extra_caps_fn else None)
    pin_prev = (W_prev[ch.idx[ch.pre + pin_bone]] @ np.c_[pin_local, np.ones(len(pin_local))].T).T[:, :3]
    dt = 1.0 / FPS / sub
    hips_hist = []
    if init == 'drape':
        W0 = pose_worlds(ch, anim, 1.0 / FPS, 1.0)
        pin0 = (W0[ch.idx[ch.pre + pin_bone]] @ np.c_[pin_local, np.ones(len(pin_local))].T).T[:, :3]
        cloth.init_state(drape_init(ch, cloth, pin0, W0))
        W_prev = W0
        caps_prev = body_caps(ch, W_prev, who, extra_caps_fn(W_prev) if extra_caps_fn else None)
        pin_prev = pin0
    for fi, (t, a) in enumerate(sched):
        W = pose_worlds(ch, anim, t, a)
        caps = body_caps(ch, W, who, extra_caps_fn(W) if extra_caps_fn else None)
        pin_now = (W[ch.idx[ch.pre + pin_bone]] @ np.c_[pin_local, np.ones(len(pin_local))].T).T[:, :3]
        for si in range(sub):
            f = (si + 1) / sub
            col.caps = [(A0 * (1 - f) + A1 * f, B0 * (1 - f) + B1 * f, r) for (A0, B0, r), (A1, B1, _) in zip(caps_prev, caps)]
            tgt = pin_prev * (1 - f) + pin_now * f
            cloth.step(dt, tgt, col, iters=iters, margin=margin, damping=damping, friction=friction,
                       pin_alpha_scale=pin_alpha_scale)
        caps_prev = caps; pin_prev = pin_now
        frames_pos.append(cloth.x.reshape(cloth.C, cloth.R, 3).copy())
        hips_hist.append(W[ch.idx[ch.pre + pin_bone]].copy())
    frames_pos = np.array(frames_pos); hips_hist = np.array(hips_hist)
    if debug_all: pickle.dump((frames_pos, hips_hist), open(debug_all, 'wb'))
    # take last cycle, with closure blend using previous cycle
    L = len(sched)
    cyc2 = frames_pos[L - 2 * N: L - N]   # previous cycle  (frames for k=1..N)
    cyc3 = frames_pos[L - N: L]           # last cycle
    h2 = hips_hist[L - 2 * N: L - N]; h3 = hips_hist[L - N: L]
    # closure: blend last 25% of cycle toward previous cycle's trajectory shifted so that end==start
    # end of cycle3 (k=N) should equal start of cycle3 pose (k=1 of next cycle) -> use first frame of cycle3 shifted by one frame
    out = cyc3.copy()
    b = max(4, int(0.3 * N))
    start_pos = cyc3[0]            # frame k=1 (== frame after k=N in the next cycle)
    # simulated continuation: cycle 4 isn't simulated, approximate using cycle 3 -> blend toward cycle3[0]
    for k in range(N - b, N):
        wgt = (k - (N - b) + 1) / b; wgt = wgt * wgt * (3 - 2 * wgt)
        # continuation of trajectory: cyc3[N-1] -> (next cycle k=1) = cyc3[0]. Blend toward start pose
        out[k] = cyc3[k] * (1 - wgt) + start_pos * wgt
    # frame index: out[k-1] corresponds to clip time k/24, k=1..N ; build array of N+1 frames (k=0..N)
    pos = np.concatenate([out[-1:][:0], out], 0)  # (N,...) frames k=1..N
    pos0 = out[-1][None]                           # k=0 == k=N (loop closed)
    pos = np.concatenate([pos0, out], 0)
    hips = np.concatenate([h3[-1:], h3], 0)
    return pos, hips, N


def frames_from_pos(pos):
    """pos (F,C,R,3) -> bone frames F (F,C,R,3,3) columns X,Y,Z"""
    F_, C, R, _ = pos.shape
    d = np.zeros_like(pos)
    d[:, :, :R - 1] = pos[:, :, 1:] - pos[:, :, :R - 1]
    d[:, :, R - 1] = d[:, :, R - 2]
    Y = -d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-12)
    t = np.roll(pos, -1, axis=1) - np.roll(pos, 1, axis=1)
    X = t - np.sum(t * Y, -1, keepdims=True) * Y
    X /= (np.linalg.norm(X, axis=-1, keepdims=True) + 1e-12)
    Z = np.cross(X, Y)
    return np.stack([X, Y, Z], -1)


def bake_to_trs(pos, frames, R_rest_world, hips_world, F_bind):
    """pos (F,C,R,3) world particle positions; returns local rotation quats (F,C,R,4) and translations (F,C,R,3)
    for bones with parents: row0 -> Hips, row r -> (c,r-1). R_rest_world: (3,3) rest world rotation of all cloth bones."""
    Fn, C, R, _ = pos.shape
    dR = np.einsum('fcrij,crkj->fcrik', frames, F_bind)         # F * F_bind^T
    Rw = np.einsum('fcrij,jk->fcrik', dR, R_rest_world)
    q = np.zeros((Fn, C, R, 4)); tr = np.zeros((Fn, C, R, 3))
    for f in range(Fn):
        Hr = hips_world[f][:3, :3]; Ht = hips_world[f][:3, 3]
        for c in range(C):
            for r in range(R):
                if r == 0:
                    tr[f, c, r] = Hr.T @ (pos[f, c, r] - Ht)
                    Rl = Hr.T @ Rw[f, c, r]
                else:
                    tr[f, c, r] = Rw[f, c, r - 1].T @ (pos[f, c, r] - pos[f, c, r - 1])
                    Rl = Rw[f, c, r - 1].T @ Rw[f, c, r]
                q[f, c, r] = mat2quat(Rl)
    # continuity
    for f in range(1, Fn):
        dot = np.sum(q[f] * q[f - 1], -1, keepdims=True)
        q[f] = np.where(dot < 0, -q[f], q[f])
    return q, tr
