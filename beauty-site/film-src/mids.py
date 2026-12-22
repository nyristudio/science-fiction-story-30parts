"""python mids.py p drop out.png [ids...] : synthesises every in-between picture (t=.5) and shows the ones where both halves disagree most"""
import sys, json, numpy as np, cv2
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
from motion import *
cv2.setNumThreads(1); o, sc, out = sys.argv[1:4]; only = sys.argv[4:]
def one(q):
    a, b = q; L = lambda k: np.asarray(Image.open(f'cache4/{o}-{sc}-{k}.png')); d = np.load(f'cache4/{o}-{sc}-{a}-{b}.m3.npz'); T, W = unpack(*pack(d['T'], d['W'])); I, A, B, c = between3(L(a), L(b), T, W, .5, True)
    e = cv2.blur(np.abs(A - B).mean(-1) * (1 - np.abs(2 * c - 1)), (24, 24)); H = 600 if o == 'p' else 260; i = cv2.resize(I, (int(I.shape[1] * H / I.shape[0]), H), interpolation=cv2.INTER_AREA)[..., ::-1].copy(); v = float(np.percentile(e, 99)); cv2.putText(i, f'{a}>{b} {v:.0f}', (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); return v, a, b, i
if __name__ == '__main__':
    s = [x for x in json.load(open(f'../film/{o}.json'))['shots'] if x['name'] == sc][0]
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(one, [(a, b) for a, b in zip(s['ids'], s['ids'][1:]) if not only or a in only]))
    if not only: R.sort(key=lambda r: -r[0])
    print(' '.join(f'{a}>{b}:{q:.0f}' for q, a, b, _ in R[:30])); ims = [r[3] for r in R[:10]]
    while len(ims) < 10: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(out, np.vstack([np.hstack(ims[:5]), np.hstack(ims[5:])]))
