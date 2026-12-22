"""python encode.py p|l [-v] [--proxy] [--regrade scene]
Grades new EXR frames, writes WebP frames, motion atlases and the manifest the page's player reads. Incremental."""
import sys, os, re, json, glob, time, subprocess, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from grade import *
from motion import flow3, pack, pack_body, unpack, reach
cv2.setNumThreads(1)
HERE = os.path.dirname(os.path.abspath(__file__)); O = sys.argv[1]; PROXY = '--proxy' in sys.argv
SITE = os.path.join(HERE, 'proxy') if PROXY else os.path.join(HERE, '..', 'film'); CACHE = os.path.join(HERE, 'cache4' + ('_proxy' if PROXY else ''))
LOOK = {'drop': dict(exposure=-.58, contrast=1.27, sat=1.17, lift=(-.007, -.002, .007), pivot=.42, bloom=.13, halation=.07),
        'ritual': dict(exposure=-.38, contrast=1.24, sat=1.14, lift=(-.004, -.002, .006), pivot=.44, bloom=.12, halation=.06),
        'hall': dict(exposure=-.40, contrast=1.30, sat=.99, lift=(-.009, .001, .016), pivot=.46, bloom=.13, halation=.07, high=1.0, gain=(.970, .974, .978))}
Q = {'drop': 86, 'ritual': 86, 'hall': 84}; TD = 10; SIZE = {'p': (720, 1280), 'l': (1440, 602)}[O]


def frame(job):
    sc, v, p, c, dst, force = job
    if not force and os.path.exists(c) and os.path.exists(dst) and os.path.getmtime(c) >= os.path.getmtime(p): return 0
    a = to8(grade(load(p), **LOOK[sc])); im = Image.fromarray(a)
    if im.size != SIZE: im = im.resize(SIZE, Image.LANCZOS)
    im.save(c, compress_level=1); im.save(dst, quality=Q[sc], method=6); return 1


def pair(job):
    a, b, ck, g, flat = job; t = max(os.path.getmtime(p) for p in (a, b, g) if os.path.exists(p))
    if os.path.exists(ck) and os.path.getmtime(ck) >= t: return
    T, W, n = flow3(np.asarray(Image.open(a)), np.asarray(Image.open(b)), np.load(g) if os.path.exists(g) else None, TD, flat=flat); np.savez(ck, T=T, W=W, n=n)


def geometry(job):  # true motion for every neighbouring pair that has none yet
    sc, vs, ids = job; out = []; miss = [(x, y) for x, y, a, b in zip(vs, vs[1:], ids, ids[1:]) if not os.path.exists(f'{HERE}/geo/{sc}_{O}/{a}-{b}.npz')]; wet = [q for q in miss if sc == 'drop' and q[1] <= 44]
    for how, L in ((['geo_drop.py'], wet), (['geo.py', sc], [q for q in miss if q not in wet])):  # the liquid has its own layer
        if L: r = subprocess.run([sys.executable, *how, O, ','.join(f'{x:g}:{y:g}' for x, y in L)], cwd=HERE, capture_output=True, text=True); out.append(r.stdout.strip().split('\n')[-1] + ('' if r.returncode == 0 else r.stderr[-400:]))
    return '\n'.join(out)


if __name__ == '__main__':
    os.makedirs(f'{SITE}/{O}', exist_ok=True); os.makedirs(CACHE, exist_ok=True); t0 = time.time(); man = {'td': TD, 'w': SIZE[0], 'h': SIZE[1], 'shots': []}; tot = 0; force = sys.argv[sys.argv.index('--regrade') + 1] if '--regrade' in sys.argv else ''
    with ProcessPoolExecutor(3) as ex:
        plan = {}
        for sc in ('drop', 'ritual', 'hall'):
            fs = {float(re.search(r'f([\d.]+)\.exr$', p).group(1)): p for d in ([f'out/{sc}_{O}_t'] if PROXY else []) + [f'out/{sc}_{O}'] for p in glob.glob(f'{d}/f*.exr') if 'tmp' not in p}
            if len(fs) < 2: continue
            vs = sorted(fs); ids = [f'{int(round(v * 4)):03d}' for v in vs]; plan[sc] = (vs, ids, [fs[v] for v in vs])
        jobs = [(sc, v, p, f'{CACHE}/{O}-{sc}-{k}.png', f'{SITE}/{O}/{sc}-{k}.webp', force in (sc, 'all')) for sc, (vs, ids, ps) in plan.items() for v, k, p in zip(vs, ids, ps)]; new = sum(ex.map(frame, jobs))
        for m in ex.map(geometry, [(sc, vs, ids) for sc, (vs, ids, ps) in plan.items()]):
            if m: print(m)
        list(ex.map(pair, [(f'{CACHE}/{O}-{sc}-{a}.png', f'{CACHE}/{O}-{sc}-{b}.png', f'{CACHE}/{O}-{sc}-{a}-{b}.m3.npz', f'{HERE}/geo/{sc}_{O}/{a}-{b}.npz', sc != 'drop') for sc, (vs, ids, ps) in plan.items() for a, b in zip(ids, ids[1:])]))
    for sc, (vs, ids, ps) in plan.items():
        tiles, mag, aff = [], [], []
        for a, b in zip(ids, ids[1:]):
            d = np.load(f'{CACHE}/{O}-{sc}-{a}-{b}.m3.npz'); t, m, M = pack(d['T'], d['W']); tiles.append(t); mag.append(m); aff.append([float(x) for x in M.ravel()])
            if '-v' in sys.argv: print(f'  {sc} {a}>{b} rest {m:.0f}px one-sided {np.mean(np.abs(d["W"] - .5) > .25) * 100:.0f}% {d["n"]}')
        body, bmag, baff, bbox = [-1] * len(tiles), [], [], []
        for i, (a, b) in enumerate(zip(ids, ids[1:])):  # second layer: tiles of the liquid behind all others
            g = f'{HERE}/geo/{sc}_{O}/{a}-{b}.npz'; G = np.load(g) if os.path.exists(g) else {}
            if 'sd' in G: bbox.append(reach(unpack(tiles[i], mag[i], np.reshape(aff[i], (2, 3)))[0], G['Fb'], G['sd'], TD)); t, m, M = pack_body(G['Fb'], G['sd']); body[i] = len(tiles); tiles.append(t); bmag.append(m); baff.append([float(x) for x in M.ravel()])
        h, w = tiles[0].shape[:2]; cols = 12; rows = -(-len(tiles) // cols); A = np.full((rows * h, cols * w, 3), 128, np.uint8)
        for i, T in enumerate(tiles): r, c = divmod(i, cols); A[r * h:(r + 1) * h, c * w:(c + 1) * w] = T
        Image.fromarray(A).save(f'{SITE}/{O}/{sc}-flow.webp', lossless=True, quality=100, method=6); fl = os.path.getsize(f'{SITE}/{O}/{sc}-flow.webp'); size = sum(os.path.getsize(f'{SITE}/{O}/{sc}-{k}.webp') for k in ids); tot += fl + size
        man['shots'].append(dict(name=sc, keys=vs, ids=ids, mag=mag, aff=aff, cols=cols, rows=rows, **(dict(body=body, bmag=bmag, baff=baff, bbox=bbox) if bmag else {}))); print(f'ENC {O} {sc}: {len(ids)} frames {size/1e6:.2f} MB, motion {fl//1024} KB')
    json.dump(man, open(f'{SITE}/{O}.json', 'w'), separators=(',', ':')); print(f'ENC {O} total {tot/1e6:.1f} MB, {new} new, {time.time()-t0:.0f}s')
