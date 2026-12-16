"""The two original outfits, split into their own nodes, with the coat skirts re-draped by the same solver."""
from build import *
from geo import *
from seated import Drape
CFG = {'husband': dict(Y_W=0.945, Y_H=0.598), 'wife': dict(Y_W=0.900, Y_H=0.384)}

def parts(who):
    ch = Ch(who); out = []; c = CFG[who]; Y_W, Y_H = c['Y_W'], c['Y_H']
    hip = ch.bp('Hips'); cx, cz = hip[0], hip[2]
    raw = g.j['meshes'][g.nodes[ch.body_mesh_node]['mesh']]['primitives']
    V0 = []; T0 = []; o = 0
    for m in ('coat_vc', 'rib'):
        p = ch.prims[m]; V0.append(p['POSITION']); T0.append(p['idx'].reshape(-1, 3) + o); o += len(p['POSITION'])
    V0, T0 = np.concatenate(V0), np.concatenate(T0)
    th = np.linspace(-np.pi, np.pi, 145); ys = np.linspace(Y_H, 1.02, 70)
    RR = ray_radii(V0, T0, cx, cz, th[:-1], ys); RR = fill_smooth(RR, 2.5, 1.5); RR = np.r_[RR, RR[:1]]
    def prof(t_, y):
        t_, y = np.broadcast_arrays(t_, y)
        fc = (np.mod(t_ + np.pi, 2 * np.pi)) / (2 * np.pi) * 144; fr = np.interp(y, ys, np.arange(70))
        return map_coordinates(RR, [fc, fr], order=1, mode='nearest')
    D = Drape(ch, prof, Y_W, Y_H, C=176, R=56, fold_n=10, fold_amp=0.015, relax=15, margin=0.019, smooth=4.5)
    keep_as_is = []
    for pr in raw:
        mat = g.j['materials'][pr['material']]['name']
        if mat in CLASSIC_SHARED: continue
        p = ch.prims[mat]; V = p['POSITION'].copy(); T = p['idx'].reshape(-1, 3)
        J, W = p['JOINTS_0'].copy(), p['WEIGHTS_0'].astype(float).copy()
        col = p.get('COLOR_0')
        if mat in ('coat_vc', 'rib', 'button'):
            low = V[:, 1] < Y_W
            J[low], W[low] = ch.rigid(low.sum(), 'Hips')
            isc = np.array(['Cloth_' in n for n in ch.joint_names])[J] & (W > 0)
            if isc.any(): J[isc] = ch.jid('Spine')
            S = D.seated(V, J, W, ramp=0.045)
            out.append(part(who, 'classic', f'Classic_{who}_{mat}', V, T, pr['material'], J, W, None, S, col, p.get('NORMAL')))
        elif mat == 'trousers':
            for sd in ('Left', 'Right'):                 # pull the covered part of the legs inside the coat
                hp, kn = ch.bp(sd + 'UpLeg'), ch.bp(sd + 'Leg'); sel = (V[:, 0] - cx) * (hp[0] - cx) > 0
                t = np.clip((V[sel, 1] - kn[1]) / (hp[1] - kn[1]), 0, 1)
                ax = kn[None] + t[:, None] * (hp - kn)[None]; rel = V[sel] - ax; rel[:, 1] = 0
                V[sel] -= rel * (0.16 * smoothstep((V[sel, 1] - (Y_H + 0.03)) / 0.10))[:, None]
            out.append(part(who, 'classic', f'Classic_{who}_trousers', V, T, pr['material'], J, W, None, None, col, p.get('NORMAL')))
        else:
            keep_as_is.append(pr)
    return ch, out, keep_as_is
