"""Procedural, tileable, lossless textures (PNG) for the new outfits."""
import numpy as np, io
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates

rng = np.random.default_rng(7)

def save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path, compress_level=6)   # lossless PNG
    return path

def tile_noise(n, sigma, seed):
    r = np.random.default_rng(seed); a = r.standard_normal((n, n))
    a = gaussian_filter(a, sigma, mode='wrap'); a -= a.min(); a /= a.max(); return a

def normal_from_height(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    nz = np.ones_like(h); l = np.sqrt(gx**2 + gy**2 + nz**2)
    n = np.stack([-gx / l, gy / l, nz / l], -1)           # glTF: +Y up in tangent space => flip v-gradient sign
    return (n * 0.5 + 0.5) * 255

def voronoi_cells(n, cells, seed, relax=2):
    """tileable voronoi via KD-tree: cell id, nearest dist, second-nearest dist"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed)
    pts = r.random((cells, 2)) * n
    tiled = np.concatenate([pts + np.array([oy, ox]) for oy in (-n, 0, n) for ox in (-n, 0, n)])
    ids = np.tile(np.arange(cells), 9)
    tree = cKDTree(tiled)
    yy, xx = np.mgrid[0:n, 0:n]
    q = np.stack([yy.ravel(), xx.ravel()], 1).astype(float)
    d, i = tree.query(q, k=2, workers=2)
    return ids[i[:, 0]].reshape(n, n), d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), pts

# ---------------- black croc-embossed leather ----------------
def croc(n=2048):
    idx, d1, d2, pts = voronoi_cells(n, 150, 3)
    edge = np.clip((d2 - d1) / 9.0, 0, 1)               # 0 at cell borders .. 1 inside
    cell_val = np.random.default_rng(5).random(150)[idx]
    dome = np.clip(edge, 0, 1) ** 0.55
    h = dome * (0.8 + 0.2 * cell_val)
    h = gaussian_filter(h, 1.2, mode='wrap')
    base = 14 + 10 * dome + 6 * cell_val                # near black, subtle brightness per scale
    col = np.stack([base, base, base * 1.05], -1)
    nrm = normal_from_height(h, 9.0)
    # roughness (G) / metallic (B): glossy scales, rougher grooves
    rough = 255 * (0.22 + 0.5 * (1 - dome)); mr = np.stack([np.zeros_like(h), rough, np.zeros_like(h)], -1)
    return col, nrm, mr

# ---------------- floral granny print ----------------
def floral(n=2048):
    img = np.zeros((n, n, 3)); img[:] = (58, 44, 52)
    r = np.random.default_rng(11)
    m = tile_noise(n, 22, 4); img *= (0.9 + 0.22 * m[..., None])
    def blob(cx, cy, rad, col, a=1.0, aspect=1.0, ang=0.0):
        R = int(rad * max(1, aspect) + 4)
        ca, sa = np.cos(ang), np.sin(ang)
        ys = (np.arange(-R, R + 1) + int(round(cy))) ; xs = (np.arange(-R, R + 1) + int(round(cx)))
        dy = (ys - cy)[:, None]; dx = (xs - cx)[None, :]
        u = dx * ca + dy * sa; v = (-dx * sa + dy * ca) * aspect
        w = np.clip((rad - np.sqrt(u * u + v * v)) / 1.6, 0, 1) * a
        yi = ys % n; xi = xs % n
        sub = img[np.ix_(yi, xi)]
        sub = sub * (1 - w[..., None]) + np.array(col)[None, None] * w[..., None]
        img[np.ix_(yi, xi)] = sub
    cell = 128
    for gy in range(n // cell):
        for gx in range(n // cell):
            jx = (gx + 0.5 + (0.5 if gy % 2 else 0)) * cell + r.uniform(-18, 18); jy = (gy + 0.5) * cell + r.uniform(-14, 14)
            kind = r.random()
            for k in range(3):
                ang = r.uniform(0, 2 * np.pi); off = 20
                blob(jx + np.cos(ang) * off, jy + np.sin(ang) * off, 9, (96, 86, 72), 0.9, 2.2, ang)
            pc = (214, 200, 226) if kind < 0.6 else (236, 228, 214)
            for k in range(5):
                a_ = k * 2 * np.pi / 5 + r.uniform(0, 1)
                blob(jx + np.cos(a_) * 9, jy + np.sin(a_) * 9, 8, pc, 1.0)
            blob(jx, jy, 5.5, (150, 120, 96), 1.0)
            for k in range(2):
                blob(jx + r.uniform(-48, 48), jy + r.uniform(-48, 48), 4, (200, 188, 206), 0.9)
    img = gaussian_filter(img, (0.7, 0.7, 0), mode='wrap')
    Y, X = np.mgrid[0:n, 0:n]
    wv = (np.sin(X * 1.9) * np.sin(Y * 1.9)); img *= (0.96 + 0.04 * wv[..., None])
    h = 0.5 + 0.5 * wv * 0.3
    return img, normal_from_height(h, 1.2), None

# ---------------- gold brocade / zari embroidery (khussa) ----------------
def brocade(n=2048):
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    base = np.array([196, 154, 62.0]); dark = np.array([128, 92, 28.0]); light = np.array([244, 210, 122.0])
    # leather-ish grain
    g = tile_noise(n, 1.4, 9) * 0.5 + tile_noise(n, 5, 10) * 0.5
    # scrolling paisley / vine pattern as sum of waves, thresholded into thread lines
    t = 2 * np.pi / (n / 4)
    f = np.sin(X * t * 1.0 + 2.2 * np.sin(Y * t * 1.0)) + np.sin(Y * t * 1.0 + 2.2 * np.sin(X * t * 1.0 + 1.1))
    lines = np.exp(-(np.abs(np.sin(f * 3.0)) ** 2) * 14)         # thin thread ridges
    # medallion dots grid
    dots = np.zeros((n, n))
    cell = n // 8
    for gy in range(8):
        for gx in range(8):
            cx = (gx + 0.5) * cell; cy = (gy + 0.5) * cell
            d = np.hypot(X - cx, Y - cy); dots += np.exp(-(d / 11) ** 4) + 0.5 * np.exp(-((d - 26) / 3) ** 2)
    emb = np.clip(lines * 0.9 + dots, 0, 1)
    h = gaussian_filter(emb, 1.0, mode='wrap') * 0.8 + g * 0.15
    col = base[None, None] * (0.86 + 0.28 * g[..., None])
    col = col * (1 - emb[..., None] * 0.0) + (light - base)[None, None] * emb[..., None] * 0.75
    col -= (base - dark)[None, None] * (np.clip(gaussian_filter(emb, 3, mode='wrap') * 2.2 - emb, 0, 1))[..., None] * 0.55   # shadow halo
    nrm = normal_from_height(h, 6.0)
    rough = 255 * (0.42 - 0.22 * emb); mr = np.stack([np.zeros((n, n)), rough, 255 * (0.35 + 0.35 * emb)], -1)
    return col, nrm, mr

# ---------------- generic weaves / knits / tweed / fur ----------------
def tweed(n=2048):
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    p = 16
    herr = ((X // p + ((Y + (X // p) % 2 * p / 2) // p)) % 2)        # herringbone-ish blocks
    diag = (np.floor((X + Y * (1 - 2 * ((X // p) % 2))) / 4) % 2)
    yarn = tile_noise(n, 0.9, 21) * 0.6 + tile_noise(n, 2.5, 22) * 0.4
    grey = 118 + 34 * (herr * 0.6 + diag * 0.4) + 40 * (yarn - 0.5)
    flec = (tile_noise(n, 1.2, 23) > 0.86) * 55 - (tile_noise(n, 1.2, 24) > 0.88) * 45
    v = np.clip(grey + flec, 0, 255)
    col = np.stack([v * 1.0, v * 0.99, v * 0.96], -1)
    h = (herr * 0.6 + diag * 0.4) * 0.5 + yarn * 0.5
    return col, normal_from_height(h, 3.0), None

def knit(n=2048):
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    # ribbed turtleneck knit: vertical ribs + 'v' stitches
    rib = 0.5 + 0.5 * np.sin(X * 2 * np.pi / 16)
    st = np.abs(((Y % 22) / 22 - 0.5)) * 2
    stitch = np.clip(1 - np.abs(((X % 16) / 16 - 0.5) * 2 - (st - 0.5) * 0.9), 0, 1) * 0.3
    yarn = tile_noise(n, 1.0, 31)
    h = rib * 0.7 + stitch + yarn * 0.15
    base = np.array([158, 150, 142.0])
    col = base[None, None] * (0.78 + 0.34 * h[..., None] / 1.1) * (0.94 + 0.12 * yarn[..., None])
    return col, normal_from_height(h, 5.0), None

def fur(n=2048):
    # soft fur clumps: elongated noise streaks, cream with darker tips
    a = tile_noise(n, (1.2, 8), 41) if False else None
    base = np.random.default_rng(42).standard_normal((n, n))
    s = gaussian_filter(base, (9, 1.3), mode='wrap'); s2 = gaussian_filter(np.random.default_rng(43).standard_normal((n, n)), (16, 2.4), mode='wrap')
    s = (s - s.min()) / (s.max() - s.min()); s2 = (s2 - s2.min()) / (s2.max() - s2.min())
    t = np.clip(0.6 * s + 0.4 * s2, 0, 1)
    light = np.array([226, 208, 176.0]); dark = np.array([132, 104, 74.0]); mid = np.array([190, 166, 128.0])
    c = np.where(t[..., None] > 0.5, mid + (light - mid) * ((t[..., None] - 0.5) * 2), dark + (mid - dark) * (t[..., None] * 2))
    fine = tile_noise(n, 0.8, 44); c *= (0.88 + 0.24 * fine[..., None])
    return c, normal_from_height(t * 0.8 + fine * 0.2, 6.0), None

def nylon(n=1024, color=(222, 164, 28)):
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    rip = ((np.floor(X / 12) % 2) * 0.5 + (np.floor(Y / 12) % 2) * 0.5)
    wv = np.sin(X * 2.2) * np.sin(Y * 2.2)
    h = 0.5 + 0.1 * wv + 0.05 * (np.abs(((X % 12) - 6)) < 1) + 0.05 * (np.abs(((Y % 12) - 6)) < 1)
    nz = tile_noise(n, 3, 51)
    col = np.array(color, float)[None, None] * (0.95 + 0.06 * nz[..., None]) * (0.97 + 0.03 * wv[..., None])
    return col, normal_from_height(h, 3.0), None

def cotton(n=1024, color=(240, 236, 228), eyelet=False):
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    wv = np.sin(X * 2.6) * np.sin(Y * 2.6); nz = tile_noise(n, 1.5, 61)
    h = 0.5 + 0.15 * wv + 0.2 * nz
    col = np.array(color, float)[None, None] * (0.95 + 0.04 * wv[..., None]) * (0.97 + 0.05 * nz[..., None])
    if eyelet:   # broderie-anglaise style holes (darker, with a thread ring)
        cell = 64; R = 14
        ly, lx = np.mgrid[-R:R + 1, -R:R + 1].astype(float); d = np.hypot(lx, ly)
        hole = np.exp(-(d / 5.0) ** 4); ring = np.exp(-((d - 9) / 1.6) ** 2)
        for gy in range(n // cell):
            for gx in range(n // cell):
                cy = int((gy + 0.5) * cell); cx = int((gx + 0.5) * cell)
                yi = (np.arange(-R, R + 1) + cy) % n; xi = (np.arange(-R, R + 1) + cx) % n
                ix = np.ix_(yi, xi)
                col[ix] = col[ix] * (1 - hole[..., None] * 0.35) + ring[..., None] * 8
                h[ix] += ring * 0.5 - hole * 0.4
    return col, normal_from_height(h, 2.5), None

def cotton_plain(n=1024, color=(232, 222, 202)):
    return cotton(n, color)

def build_all(out='/home/claude/work/tex'):
    import os; os.makedirs(out, exist_ok=True)
    for name, fn in [('croc', croc), ('floral', floral), ('brocade', brocade), ('tweed', tweed), ('knit', knit), ('fur', fur),
                     ('nylon_yellow', nylon), ('apron_cotton', lambda: cotton(2048, (244, 240, 232), eyelet=True)),
                     ('ivory_cotton', lambda: cotton(1024, (236, 226, 204)))]:
        col, nrm, mr = fn()
        save(col, f'{out}/{name}_color.png'); save(nrm, f'{out}/{name}_normal.png')
        if mr is not None: save(mr, f'{out}/{name}_mr.png')
        print('wrote', name)
if __name__ == '__main__':
    build_all()
