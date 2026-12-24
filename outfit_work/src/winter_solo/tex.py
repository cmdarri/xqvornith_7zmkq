"""Procedural, tileable fabric / leather textures for the winter outfits."""
import numpy as np, io, os
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tex')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)

def noise(n, sig):
    z = gaussian_filter(rng.standard_normal((n, n)), sig, mode='wrap'); return z / z.std()

def normal_from(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    N = np.stack([-dx, dy, np.ones_like(h)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return (N * 0.5 + 0.5) * 255

def save(name, rgb, q=90):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(f'{OUT}/{name}.jpg', quality=q)

def cloth(name, base, h, shade, fleck=0.0, nk=2.0):
    col = np.array(base, float)[None, None] * (1 + shade[..., None])
    if fleck: col = col * (1 + fleck * noise(h.shape[0], 0.6)[..., None])
    save(name + '_c', col); save(name + '_n', normal_from(h, nk), 92)

N = 512
y, x = np.mgrid[0:N, 0:N] / N
# brushed wool with a fine herringbone
def herring(freq=64, bands=16):
    zig = np.abs(((x * bands) % 2) - 1)
    return np.sin(2 * np.pi * (y * freq + zig * freq / bands))
def wool(name, base, amp=0.035, fleck=0.035):
    h = 0.55 * herring() + 0.22 * noise(N, 1.0) + 0.15 * noise(N, 3.0)
    cloth(name, base, h, amp * herring() * 0.6 + 0.012 * noise(N, 4) + 0.008 * noise(N, 14), fleck, 0.45)
wool('camel', (178, 130, 82), 0.045, 0.018)
wool('flannel', (70, 68, 72), 0.02, 0.07)

def rib(name, base, ribs, amp=0.13):
    u = (x * ribs) % 1.0
    r = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
    st = 0.5 + 0.5 * np.sin(2 * np.pi * (y * ribs * 1.6 + np.abs(u - 0.5) * 1.3))
    h = r * 1.0 + 0.35 * st + 0.08 * noise(N, 1.2)
    cloth(name, base, h, amp * (r - 0.7) + 0.05 * (st - 0.5) + 0.02 * noise(N, 3), 0.03, 7.0)
rib('turtle_cream', (222, 208, 180), 24)
rib('turtle_green', (40, 74, 58), 24)
rib('beanie_rust', (158, 72, 38), 16, 0.20)
rib('cord', (112, 76, 48), 20, 0.20)

def knit_v(cols, rows):
    """stockinette V stitches"""
    u = (x * cols) % 1.0; v = (y * rows) % 1.0
    a = np.exp(-(((u - 0.28) - (v - 0.5) * 0.28) / 0.17) ** 2); b = np.exp(-(((u - 0.72) + (v - 0.5) * 0.28) / 0.17) ** 2)
    return np.maximum(a, b)
h = knit_v(32, 32) + 0.12 * noise(N, 1.0)
cloth('scarf_wine', (122, 26, 36), h, 0.16 * (h - 0.6) + 0.04 * noise(N, 5), 0.06, 3.5)
cloth('pom_cream', (232, 222, 200), noise(N, 2.0), 0.08 * noise(N, 2.0), 0.05, 2.0)

# cable knit: two-strand cables separated by reverse stockinette
M = 1024
Y, X = np.mgrid[0:M, 0:M] / M
def cable_height():
    cols = 4; u = (X * cols) % 1.0; hgt = 0.18 * np.sin(2 * np.pi * Y * 96) * 0.5 + 0.1
    turns = 6
    for k in (0, 1):
        c = 0.5 + 0.17 * np.sin(2 * np.pi * Y * turns / 2 + k * np.pi)
        d = np.abs(u - c) / 0.155
        rope = np.sqrt(np.clip(1 - d ** 2, 0, 1))
        over = 0.25 * np.cos(2 * np.pi * Y * turns / 2 + k * np.pi)
        ply = 0.14 * np.sin(2 * np.pi * (Y * 64 + (u - c) * 7))
        hgt = np.maximum(hgt, np.where(d < 1, rope * (1.0 + over) + ply * rope, 0))
    side = np.abs(u - 0.06) / 0.05; side2 = np.abs(u - 0.94) / 0.05
    for s in (side, side2):
        hgt = np.maximum(hgt, np.where(s < 1, 0.6 * np.sqrt(np.clip(1 - s ** 2, 0, 1)) * (0.8 + 0.2 * np.sin(2 * np.pi * Y * 96)), 0))
    return hgt
h = gaussian_filter(cable_height(), 1.2, mode='wrap')
cav = h - gaussian_filter(h, 12, mode='wrap')
col = np.array((226, 213, 184), float) * (1 + (0.20 * np.clip(cav, -0.8, 0.5) + 0.02 * noise(M, 2))[..., None])
save('cable_c', col); save('cable_n', normal_from(h, 9.0), 92)

def cells(n, count):
    from scipy.spatial import cKDTree
    pts = rng.random((count, 2))
    g = np.stack(np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n), -1).reshape(-1, 2)
    d, _ = cKDTree(pts, boxsize=1.0).query(g, k=2)
    return (d[:, 1] - d[:, 0]).reshape(n, n) * np.sqrt(count)
def leather(name, base, count=2600, k=2.2):
    c = np.clip(cells(N, count) * 2.2, 0, 1)
    h = c + 0.2 * noise(N, 1.0) + 0.25 * noise(N, 14)
    patina = 0.045 * noise(N, 40) + 0.022 * noise(N, 10)
    cloth(name, base, h, 0.10 * (c - 0.7) + patina, 0.02, k)
leather('leather_brown', (112, 62, 33))
leather('leather_choc', (68, 40, 26), 3400, 1.6)
leather('leather_tan', (156, 98, 52), 3000, 1.8)

# shearling / sherpa curls
c = cells(N, 900); curl = np.clip(c * 1.4, 0, 1)
h = curl * 1.6 + 0.5 * noise(N, 1.2) + 0.4 * noise(N, 3)
cloth('sherpa', (232, 220, 194), h, 0.13 * (curl - 0.6) + 0.03 * noise(N, 2), 0.04, 1.6)

# felt
h = noise(N, 1.0) * 0.6 + noise(N, 5) * 0.4
cloth('felt', (84, 56, 40), h, 0.05 * noise(N, 2) + 0.04 * noise(N, 30), 0.04, 0.8)

# denim twill
tw = np.sin(2 * np.pi * (x + y) * 96)
h = tw * 0.5 + noise(N, 0.8) * 0.4
cloth('denim', (48, 62, 88), h, 0.06 * tw + 0.07 * noise(N, 1.0) + 0.05 * noise(N, 20), 0.05, 1.4)

# tortoiseshell
a = noise(256, 9); b = noise(256, 4)
m = np.clip(0.5 + 0.55 * a + 0.3 * b, 0, 1)[..., None]
col = np.array((34, 16, 8), float) * (1 - m) + np.array((150, 84, 30), float) * m
save('tortoise_c', col, 93)
print({f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in sorted(os.listdir(OUT))})
