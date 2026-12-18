"""Wife: long brown pin-striped wool coat with a black fur shawl collar, tan fur hat, navy scarf, blue knitted gloves, black winter boots.
Trousers are the classic ones."""
from winter import *
WHO, OUT = 'wife', 'wintercoat'
STRIPE = M('wc_wool_stripe', tex='wool_stripe_color.png', normal='wool_stripe_normal.png', double=True, rough=0.93)
BTN = M('wc_button', color=(0.045, 0.030, 0.026), rough=0.35, metal=0.1, double=True)
FURB = M('wc_fur_black', tex='fur_black_color.png', normal='fur_black_normal.png', double=True, rough=1.0)
FURB_H = M('wc_fur_black_hairs', color=(0.045, 0.043, 0.047), rough=1.0, double=True)
SCARF = M('wc_scarf', tex='knit_navy_color.png', normal='knit_navy_normal.png', double=True, rough=0.96)
GLOVE = M('wc_glove', tex='knit_blue_color.png', normal='knit_blue_normal.png', double=True, rough=0.97)
HATF = M('wc_hat_fur', tex='fur_color.png', normal='fur_normal.png', color=(0.86, 0.80, 0.72), double=True, rough=1.0)
HATH = M('wc_hat_hairs', color=(0.60, 0.48, 0.34), rough=1.0, double=True)
BOOT = M('wc_boot', color=(0.024, 0.024, 0.027), rough=0.34, double=True)
SOLE = M('wc_midsole', color=(0.06, 0.06, 0.065), rough=0.8, double=True)
OUTS = M('wc_outsole', color=(0.02, 0.02, 0.022), rough=0.9, double=True)
SOCK = M('wc_sock', color=(0.06, 0.06, 0.07), rough=0.9, double=True)
SHOE = dict(tag='Boot', L=0.262, heel=0.062, wid=[.022, .034, .038, .038, .044, .041, .036, .026], ht=[.080, .086, .080, .070, .060, .050, .040, .026],
            sole_t=0.034, out_t=0.012, shaft_r=0.040, shaft_h=0.150, opening=None, tile=0.14, mat=BOOT, sole_mat=SOLE, out_mat=OUTS, sock_mat=SOCK, sole_over=0.005)

def parts():
    k = Kit(WHO, OUT, Y_W=0.900, Y_H=0.384, TOP=1.285, off=0.010)
    k.shell(STRIPE, 0.22, 'Wintercoat_Shell')
    k.sleeves(STRIPE, STRIPE, 0.22, grow=0.010, name='Wintercoat_Sleeves')
    k.buttons(BTN, [1.02, 0.90, 0.78, 0.66], r0=0.010)
    k.pockets(STRIPE, 0.22, yhi=0.80, ylo=0.74, t0=0.62, t1=1.30)
    k.scarf(SCARF, y_neck=1.292, tails=((0.06, 0.05), (-0.05, 0.04)), tail_len=0.12, tail_w=0.04)
    # fur shawl collar: a tube that runs up the front edges, round the shoulders and the neck
    u = np.linspace(0, 1, 140)
    ka = [0.20, 0.45, 0.95, 1.85, np.pi, 2 * np.pi - 1.85, 2 * np.pi - 0.95, 2 * np.pi - 0.45, 2 * np.pi - 0.20]
    ky = [1.085, 1.195, 1.268, 1.300, 1.312, 1.300, 1.268, 1.195, 1.085]
    uk = np.linspace(0, 1, len(ka))
    ang = gaussian_filter1d(np.interp(u, uk, ka), 2, mode='nearest'); yk = gaussian_filter1d(np.interp(u, uk, ky), 2, mode='nearest')
    rk = np.maximum(k.body_r(ang, np.minimum(yk, 1.28)) + 0.030, 0.085 + 0.0 * ang)
    path = np.stack([k.cx + rk * np.sin(ang), yk, k.cz + rk * np.cos(ang)], 1)
    path = gaussian_filter1d(path, 2.5, axis=0, mode='nearest')
    taper = np.sin(np.pi * np.clip(u, 0.01, 0.99)) ** 0.3
    k.fur_tube('Wintercoat_FurCollar', path, 0.050 * taper, 0.044 * taper, 24, 0.014, 3, FURB, FURB_H, 0.12, k.src, hairs=8000, hair_len=(0.006, 0.012))
    k.gloves(GLOVE, tile=0.05, name='Wintercoat_Gloves')
    k.hat(HATF, 0.12, HATF, 0.12, yb_front=1.540, yb_back=1.505, y_top=1.682, off0=0.014, off_b=0.026, crown_h=0.028, wall_p=0.9,
          rim_r=(0.030, 0.026), rim_noise=0.010, hairs=4000, hair_len=(0.003, 0.006), crown_hairs=22000, hair_mat=HATH, name='Wintercoat_Hat')
    k.shoes(SHOE)
    return k.ch, k.out
