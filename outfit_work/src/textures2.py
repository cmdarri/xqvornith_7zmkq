"""Procedural, tileable, lossless textures (PNG) for the winter outfits (overcoat / winter coat sets)."""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures import save, tile_noise, normal_from_height, voronoi_cells, knit as _knit

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'textures'))

def wool_black(n=1024):
    """black melton wool: tight twill + soft felt noise"""
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    twill = 0.5 + 0.5 * np.sin((X + Y) * 2 * np.pi / 6)
    felt = tile_noise(n, 1.0, 101) * 0.6 + tile_noise(n, 3.0, 102) * 0.4
    v = 22 + 9 * twill * 0.5 + 12 * (felt - 0.5)
    col = np.stack([v, v, v * 1.06], -1)
    return col, normal_from_height(twill * 0.35 + felt * 0.4, 2.2), None

def wool_stripe(n=1024):
    """brown-mauve wool with fine light vertical pin stripes (u runs across the stripes)"""
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    felt = tile_noise(n, 1.0, 111) * 0.6 + tile_noise(n, 3.0, 112) * 0.4
    P = n // 16                                           # 16 stripes per tile
    ph = (X % P) / P
    stripe = np.exp(-((ph - 0.5) / 0.07) ** 2)           # thin light line
    twin = np.exp(-((ph - 0.5 - 0.17) / 0.05) ** 2) * 0.5
    base = np.array([88, 76, 76.0]); line = np.array([172, 164, 164.0])
    col = base[None, None] * (0.88 + 0.24 * felt[..., None])
    col = col + (line - base)[None, None] * np.clip(stripe + twin, 0, 1)[..., None] * (0.6 + 0.4 * felt[..., None])
    h = felt * 0.5 + stripe * 0.35
    return col, normal_from_height(h, 2.6), None

def astrakhan(n=1024, base=(16, 16, 18), light=(52, 52, 58), cells=3200, seed=5):
    """tight curly karakul fur: dense voronoi curls with lit tops and dark crevices"""
    idx, d1, d2, pts = voronoi_cells(n, cells, seed)
    edge = np.clip((d2 - d1) / 3.2, 0, 1)
    dome = np.clip(1 - d1 / (d2 + 1e-6), 0, 1) ** 0.6
    r = np.random.default_rng(seed + 1).random(cells)[idx]
    h = gaussian_filter(dome * (0.7 + 0.3 * r) * (0.35 + 0.65 * edge), 0.8, mode='wrap')
    t = np.clip(h * 1.15, 0, 1)[..., None]
    col = np.array(base, float)[None, None] * (1 - t) + np.array(light, float)[None, None] * t
    return col, normal_from_height(h, 8.0), None

def fur_streak(n=1024, dark=(18, 17, 19), light=(70, 66, 66)):
    """long soft black fur (collar): streaky noise"""
    a = gaussian_filter(np.random.default_rng(141).standard_normal((n, n)), (10, 1.4), mode='wrap')
    b = gaussian_filter(np.random.default_rng(142).standard_normal((n, n)), (18, 2.6), mode='wrap')
    a = (a - a.min()) / (a.max() - a.min()); b = (b - b.min()) / (b.max() - b.min())
    t = np.clip(0.6 * a + 0.4 * b, 0, 1)[..., None]
    fine = tile_noise(n, 0.8, 143)[..., None]
    col = (np.array(dark, float) + (np.array(light, float) - np.array(dark, float)) * t) * (0.85 + 0.3 * fine)
    return col, normal_from_height(t[..., 0] * 0.8 + fine[..., 0] * 0.2, 6.0), None

def plaid_scarf(n=1024):
    """hand-knitted multicolour scarf: red / green / teal / navy plaid bands with a knit rib"""
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    pal = {'navy': (24, 40, 78), 'red': (150, 28, 40), 'green': (30, 98, 70), 'teal': (36, 120, 126), 'plum': (92, 34, 70)}
    def band(coord, spec):
        out = np.zeros(coord.shape + (3,)); c = coord / n * 64
        for lo, hi, name in spec:
            m = (c >= lo) & (c < hi); out[m] = pal[name]
        return out
    spec_x = [(0, 10, 'navy'), (10, 14, 'red'), (14, 24, 'green'), (24, 28, 'plum'), (28, 40, 'navy'), (40, 46, 'teal'), (46, 54, 'green'), (54, 58, 'red'), (58, 64, 'navy')]
    spec_y = [(0, 12, 'green'), (12, 18, 'red'), (18, 30, 'navy'), (30, 34, 'teal'), (34, 46, 'plum'), (46, 52, 'red'), (52, 64, 'green')]
    A = band(X, spec_x); B = band(Y, spec_y)
    col = 0.55 * A + 0.55 * B
    rib = 0.5 + 0.5 * np.sin(X * 2 * np.pi / 8)
    yarn = tile_noise(n, 1.0, 151)
    h = rib * 0.7 + yarn * 0.3
    col = col * (0.72 + 0.4 * h[..., None])
    return col, normal_from_height(h, 5.0), None

def knit_colour(color, n=1024):
    col, nrm, mr = _knit(n)
    g = col.mean(-1, keepdims=True) / 150.0
    return g * np.array(color, float)[None, None], nrm, mr

def shoe_mesh(n=1024, color=(26, 44, 92)):
    """navy mesh sneaker upper: fine woven grid"""
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    p = 8
    wx = 0.5 + 0.5 * np.sin(X * 2 * np.pi / p); wy = 0.5 + 0.5 * np.sin(Y * 2 * np.pi / p)
    h = wx * wy
    nz = tile_noise(n, 1.4, 161)
    col = np.array(color, float)[None, None] * (0.72 + 0.4 * h[..., None]) * (0.94 + 0.1 * nz[..., None])
    return col, normal_from_height(h, 3.0), None

def sherpa(n=1024):
    return astrakhan(n, base=(70, 70, 76), light=(168, 168, 174), cells=2400, seed=17)

def build_all(out=OUT):
    os.makedirs(out, exist_ok=True)
    for name, fn in [('wool_black', wool_black), ('wool_stripe', wool_stripe), ('astrakhan', astrakhan), ('fur_black', fur_streak),
                     ('plaid_scarf', plaid_scarf), ('knit_blue', lambda: knit_colour((44, 74, 156))), ('knit_navy', lambda: knit_colour((26, 38, 84))), ('shoe_navy', shoe_mesh), ('sherpa', sherpa)]:
        col, nrm, mr = fn()
        save(col, f'{out}/{name}_color.png'); save(nrm, f'{out}/{name}_normal.png')
        print('wrote', name)

if __name__ == '__main__':
    build_all()
