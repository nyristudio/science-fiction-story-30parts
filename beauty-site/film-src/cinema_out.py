"""python cinema_out.py p|l preview.png [export]   grades the cinema layers; export writes webp layers + json for the site"""
import sys, json, os, numpy as np, cv2, OpenEXR
from PIL import Image
from grade import grade, to8
O, out = sys.argv[1:3]; EXP = 'export' in sys.argv; J = json.load(open(f'out/cinema_{O}.json')); hx, hy, hw, hh = J['hole']
LOOK = dict(exposure=.55, contrast=1.16, sat=1.18, lift=(-.014, -.012, -.008), pivot=.36, bloom=.10, halation=.05)
def raw(p):
    c = OpenEXR.File(f'out/cinema_{O}_{p}.exr').channels(); a = c['RGBA'].pixels if 'RGBA' in c else np.stack([c[k].pixels for k in 'RGBA'], -1); return np.nan_to_num(np.asarray(a, np.float32), nan=0., posinf=60., neginf=0.)
def cover(w, h, x0, y0, x1, y1):  # exact pixel coverage of the screen rectangle
    X = np.clip(np.minimum(np.arange(w) + 1, x1 * w) - np.maximum(np.arange(w), x0 * w), 0, 1); Y = np.clip(np.minimum(np.arange(h) + 1, y1 * h) - np.maximum(np.arange(h), y0 * h), 0, 1); return np.outer(Y, X).astype(np.float32)
def stars(a):  # fibre-optic points in linear light, before the grade
    h, w = a.shape[:2]; k = max(w, h) / 1920
    for x, y, inv, q in J['stars']:
        cx, cy = x * w, y * h; sg = max(.55, (1.0 + 5.2 * inv * (.5 + q)) * k); r = int(sg * 4) + 2; x0, y0 = int(cx) - r, int(cy) - r
        if x0 < 0 or y0 < 0 or x0 + 2 * r >= w or y0 + 2 * r >= h: continue
        yy, xx = np.mgrid[y0:y0 + 2 * r, x0:x0 + 2 * r]; d = ((xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2) / (2 * sg * sg); a[y0:y0 + 2 * r, x0:x0 + 2 * r, :3] += (np.exp(-d) * (.35 + 3.4 * q))[..., None] * np.array([1., .80, .55])
    return a
def shade(h):  # the ceiling sinks into the dark behind the header, a touch warmer
    k = np.clip(np.linspace(0, 1, h) / (.105 if O == 'p' else .10), 0, 1)[:, None, None]; k = k * k * (3 - 2 * k); return (np.array([.62, .53, .50]) * (1 - k) + k).astype(np.float32)
L = {}
for p in ('off', 'on', 'row3', 'row2', 'row1'):
    if not os.path.exists(f'out/cinema_{O}_{p}.exr'): continue
    a = raw(p); h, w = a.shape[:2]; al = np.clip(a[..., 3:], 0, 1)
    if p in ('off', 'on'): a = stars(a.copy()); L[p] = np.dstack([grade(a[..., :3], **LOOK) * shade(h), 1 - cover(w, h, hx - 1.4 / w, hy - 1.4 / h, hx + hw + 1.4 / w, hy + hh + 1.4 / h)])
    else:
        c = np.where(al > .004, a[..., :3] / np.maximum(al, .004), 0); m = (al[..., 0] > .5).astype(np.uint8); g = grade(c, **{**LOOK, 'bloom': .04, 'halation': .02})  # straight alpha
        if (m == 0).any() and m.any(): g = np.where(al > .02, g, cv2.blur(g, (9, 9)))
        L[p] = np.dstack([g, al])
h, w = next(iter(L.values())).shape[:2]; F = cv2.imread('../film/p/drop-012.webp')[..., ::-1] / 255. if O == 'p' else cv2.imread('../film/l/drop-012.webp')[..., ::-1] / 255.
def comp(k):
    base = np.zeros((h, w, 3), np.float32); bw, bh = int(round(hw * w)), int(round(hh * h)); fw = bw + 2; fh = int(round(fw * F.shape[0] / F.shape[1])); f = cv2.resize(F.astype(np.float32), (fw, fh), interpolation=cv2.INTER_AREA)
    oy = int(fh * (.285 if O == 'p' else .5)) - bh // 2; oy = max(0, min(oy, fh - bh)); y0, x0 = int(round(hy * h)), int(round(hx * w)); f = f[oy:oy + bh + 1]; base[y0:y0 + f.shape[0], x0 - 1:x0 - 1 + fw] = f[:, :w - x0 + 1]
    for p in (k, 'row3', 'row2', 'row1'):
        if p in L: base = base * (1 - L[p][..., 3:]) + L[p][..., :3] * L[p][..., 3:]
    return base
V = [comp(k) for k in ('off', 'on') if k in L]; cv2.imwrite(out, to8(np.hstack(V))[..., ::-1])
if EXP:
    D = '../film/room'; os.makedirs(D, exist_ok=True); tot = 0
    for p, a in L.items():
        im = Image.fromarray(to8(a[..., :3]), 'RGB').convert('RGBA'); im.putalpha(Image.fromarray((a[..., 3] * 255 + .5).astype(np.uint8))); f = f'{D}/{O}-{p}.webp'; im.save(f, quality=90, alpha_quality=96, method=6); tot += os.path.getsize(f); print(f, os.path.getsize(f) // 1024, 'KB', im.size)
    json.dump({k: v for k, v in J.items() if k != 'stars'}, open(f'{D}/{O}.json', 'w')); print('total', tot // 1024, 'KB')
