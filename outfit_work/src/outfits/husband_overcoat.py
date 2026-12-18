"""Husband: long black wool overcoat (notch lapels, flap pockets, three black buttons), multicolour knitted scarf, black leather gloves,
black astrakhan (karakul) fur hat, navy fleece-collared slip-on shoes with grey sole. Trousers are the classic ones."""
from winter import *
WHO, OUT = 'husband', 'overcoat'
COAT = M('oc_wool', tex='wool_black_color.png', normal='wool_black_normal.png', double=True, rough=0.92)
BTN = M('oc_button', color=(0.012, 0.012, 0.014), rough=0.25, metal=0.25, double=True)
SCARF = M('oc_scarf', tex='plaid_scarf_color.png', normal='plaid_scarf_normal.png', double=True, rough=0.95)
GLOVE = M('oc_glove', color=(0.030, 0.029, 0.031), rough=0.36, double=True)
HAT = M('oc_astrakhan', tex='astrakhan_color.png', normal='astrakhan_normal.png', double=True, rough=0.82)
UPPER = M('oc_shoe_mesh', tex='shoe_navy_color.png', normal='shoe_navy_normal.png', double=True, rough=0.88)
SOLE = M('oc_midsole', color=(0.40, 0.41, 0.43), rough=0.78, double=True)
OUTS = M('oc_outsole', color=(0.018, 0.018, 0.02), rough=0.9, double=True)
SHERPA = M('oc_sherpa', tex='sherpa_color.png', normal='sherpa_normal.png', double=True, rough=1.0)
SOCK = M('oc_sock', color=(0.07, 0.07, 0.08), rough=0.9, double=True)
SHOE = dict(tag='Slipon', L=0.275, heel=0.066, wid=[.024, .037, .043, .044, .048, .042, .030, .014], ht=[.060, .064, .060, .054, .050, .044, .032, .016],
            sole_t=0.030, out_t=0.010, shaft_r=0.040, shaft_h=0.105, opening=(0.34, 0.26), tile=0.10, mat=UPPER, sole_mat=SOLE, out_mat=OUTS,
            collar=(0.014, 0.012), collar_mat=SHERPA, collar_tile=0.08, sock_mat=SOCK)

def parts():
    k = Kit(WHO, OUT, Y_W=0.945, Y_H=0.598, TOP=1.352, off=0.010)
    k.shell(COAT, 0.30, 'Overcoat_Shell')
    k.lapels(COAT, 0.30, y_lo=1.12, y_hi=1.335, a_in_hi=0.30, a_out_hi=0.62)
    k.collar_ring(COAT, 0.30, 1.305, 1.372, 0.088, 0.122, 0.50, 'Overcoat_Collar')
    k.sleeves(COAT, COAT, 0.30, grow=0.010, name='Overcoat_Sleeves')
    k.buttons(BTN, [1.04, 0.94, 0.84])
    k.pockets(COAT, 0.30)
    k.scarf(SCARF, y_neck=1.350, ra=0.033, rb=0.031, r_extra=0.014, tails=((0.075, 0.06), (-0.055, 0.05)), tail_len=0.12, tail_w=0.042)
    k.gloves(GLOVE, name='Overcoat_Gloves')
    k.hat(HAT, 0.10, HAT, 0.10, yb_front=1.640, yb_back=1.600, y_top=1.725, off0=0.010, off_b=0.009, crown_h=0.030, rim_r=(0.017, 0.015), rim_noise=0.006, name='Overcoat_Hat')
    k.shoes(SHOE)
    return k.ch, k.out
