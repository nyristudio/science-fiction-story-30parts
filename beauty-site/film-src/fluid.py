"""Drop impact on a deep pool. Capillary-gravity waves are the exact linear solution (Hankel transform),
the crater opening, the rebound jet and its pinched droplet are modelled on top; contours come from an implicit field."""
import numpy as np, math
from scipy.special import j0
from skimage.measure import find_contours
G_, SIG, NU = 98.1, .072, 7e-4          # 1 unit = 10 cm
K = np.linspace(.05, 170, 1500); DK = K[1] - K[0]; OM = np.sqrt(G_ * K + SIG * K ** 3)
RR = np.concatenate([np.linspace(0, .8, 800, endpoint=False), np.linspace(.8, 7, 2300)]); J = j0(np.outer(RR, K)).astype(np.float32)
A0, D0, T0 = .092, .085, .016           # crater radius, depth, opening time
def sm(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def waves(tau):
    if tau <= 0: return np.zeros_like(RR)
    if tau < T0:
        s = sm(0, 1, tau / T0); a = A0 * (.35 + .65 * s); x = (RR / a) ** 2; return -D0 * s * (1 - x) * np.exp(-x)
    t = tau - T0; A = -D0 * A0 ** 4 * K ** 2 / 8 * np.exp(-K ** 2 * A0 ** 2 / 4) * np.cos(OM * t) * np.exp(-2 * NU * K ** 2 * t)
    return (J @ (A * K * DK).astype(np.float32)).astype(np.float64)
def bump1(t, a, p, b): return np.where(t < p, sm(a, p, t), 1 - sm(p, b, t))
JET = (.034, .100, .205)
def jet(tau):
    H = .30 * bump1(tau, *JET); w = .030 + .030 * sm(.1, .2, tau) + .02 * (1 - sm(.034, .06, tau))
    return H / (1 + (RR / w) ** 2) ** 1.35, H
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
RD = .036                               # falling drop radius
TIP = 1.42                              # pipette tip height
def drop_state(tau):
    """(z, radius_x_scale) of the falling drop centre; released at tau=-T_FALL (time is stretched near release)"""
    return None
def profile(tau, drop_z=None, n=1250, far=70.):
    """-> main surface (r,z) polyline from axis outwards, list of closed droplet polylines"""
    w = waves(tau); jt, H = jet(tau); h = w + jt; d = .0014
    r = np.arange(0, .62, d); zt = max(.12, h.max() + .13); zb = min(-.02, h.min() - .05)
    z = np.arange(zb, zt, d); hr = np.interp(r, RR, h); dh = np.gradient(hr, d); R, Z = np.meshgrid(r, z)
    f = (Z - hr) / np.sqrt(1 + dh ** 2)
    tip = []
    if H > .05:                          # bulb on the jet, later a free droplet
        s = sm(.045, .098, tau); rb = .012 + .018 * s; pin = sm(.112, .150, tau); zc = np.interp(0, RR, h) - rb * .4 + pin * .085 - .9 * 98.1 * max(0, tau - .150) ** 2
        f = smin(f, np.sqrt(R ** 2 + (Z - zc) ** 2) - rb, .020 * (1 - .75 * pin)); tip.append(zc)
    if drop_z is not None and drop_z > -RD * 2: f = smin(f, np.sqrt(R ** 2 + (Z - drop_z) ** 2) - RD, .016 if drop_z < RD * 1.6 else .001)
    main, drops = None, []
    for c in find_contours(f, 0.):
        pr, pz = c[:, 1] * d, zb + c[:, 0] * d
        if pr.max() > .60: main = np.stack([pr, pz], 1)
        elif len(c) > 12 and pr.min() < .004: drops.append(np.stack([pr, pz], 1))
    if main[0, 0] > main[-1, 0]: main = main[::-1]
    main[0, 0] = 0; rf = np.concatenate([np.linspace(main[-1, 0] + .004, 6.9, 2200), np.geomspace(6.95, far, 40)])
    zf = np.interp(rf, RR, h) * (1 - sm(5.8, 6.9, rf)); P = np.vstack([main, np.stack([rf, zf], 1)])
    seg = np.hypot(*np.diff(P, axis=0).T); keep = np.r_[True, seg > 1e-7]; P = P[keep]; seg = np.hypot(*np.diff(P, axis=0).T); L = np.r_[0, np.cumsum(seg)]
    dens = 1 / (.0022 + .0042 * np.clip(P[:, 0], 0, 1.2) + .0052 * np.clip(P[:, 0] - 1.2, 0, 5) + .20 * np.clip(P[:, 0] - 6.5, 0, 100)); C = np.r_[0, np.cumsum(seg * (dens[1:] + dens[:-1]) / 2)]
    q = np.interp(np.linspace(0, C[-1], n), C, L); out = np.stack([np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])], 1); out[0, 0] = 0
    k = np.array([.25, .5, .25]); m = out.copy(); m[1:-1] = (out[:-2] * k[0] + out[1:-1] * k[1] + out[2:] * k[2]); m[0, 1] = (m[0, 1] + m[1, 1]) / 2; out = m
    nd = []
    for c in drops:
        if c[0, 1] > c[-1, 1]: c = c[::-1]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.linspace(0, s[-1], 60); c = np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1); c[0, 0] = c[-1, 0] = 0; nd.append(c)
    return out, nd
def hanging(g, wob=0.):
    """pendant drop on the pipette tip, g=0..1 growth/necking; returns closed profile (r, z relative to tip)"""
    d = .0008; r = np.arange(0, .09, d); z = np.arange(-.22, .02, d); R, Z = np.meshgrid(r, z)
    rad = .020 + (RD - .020) * sm(0, .75, g); ext = .012 + .030 * sm(0, .7, g) + .034 * sm(.6, 1, g)
    f = np.sqrt(R ** 2 + ((Z + ext) / (1 + .10 * sm(.4, .9, g))) ** 2) - rad; cap = np.sqrt(R ** 2 + (Z * 1.4) ** 2) - .021
    f = smin(f, cap, .036 * (1 - .62 * sm(.86, 1, g))); c = max(find_contours(f, 0.), key=len); p = np.stack([c[:, 1] * d, -.22 + c[:, 0] * d], 1)
    if p[0, 1] > p[-1, 1]: p = p[::-1]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], 90); p = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1); p[0, 0] = p[-1, 0] = 0; return p
if __name__ == '__main__':
    import cv2, time
    ims = []
    for tau in (-.01, .004, .014, .03, .045, .06, .08, .1, .13, .16, .2, .3, .5):
        t = time.time(); m, dr = profile(tau, None if tau > .01 else (.04 if tau < 0 else -.02)); im = np.full((300, 420, 3), 20, np.uint8)
        for P, c in [(m, (80, 200, 255))] + [(q, (255, 200, 80)) for q in dr]:
            for s in (1, -1): cv2.polylines(im, [np.stack([210 + s * P[:, 0] * 420, 200 - P[:, 1] * 420], 1).astype(np.int32)], False, c, 1, cv2.LINE_AA)
        cv2.putText(im, f'{tau:.3f}s {time.time()-t:.2f}', (8, 18), 0, .45, (200, 200, 200), 1); ims.append(im)
    for g in (.1, .6, .9, 1.):
        im = np.full((300, 420, 3), 20, np.uint8); P = hanging(g)
        for s in (1, -1): cv2.polylines(im, [np.stack([210 + s * P[:, 0] * 900, 60 - P[:, 1] * 900], 1).astype(np.int32)], False, (80, 200, 255), 1, cv2.LINE_AA)
        ims.append(im)
    while len(ims) % 5: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite('out/fluid.png', np.vstack([np.hstack(ims[i:i + 5]) for i in range(0, len(ims), 5)]))
