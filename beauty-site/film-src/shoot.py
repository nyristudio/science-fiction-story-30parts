"""python shoot.py <scene> <orient> <frames: a,b,c | a-b[:step]> [scale] [spp] [--grade]  -> out/<scene>_<orient>/fNNNN.exr"""
import sys, importlib, os, time
from lib import *
sc, ori, fr = sys.argv[1:4]; scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1.; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 48
if '-' in fr: a, b = fr.split('-'); st = int(b.split(':')[1]) if ':' in b else 1; b = int(b.split(':')[0]); fr = list(range(int(a), b + 1, st))
else: fr = [float(x) if '.' in x else int(x) for x in fr.split(',')]
S = importlib.import_module('scene_' + sc); t = time.time(); S.build(ori); setup(ori, scale, spp, **getattr(S, 'RENDER', {})); print(f'BUILD {time.time()-t:.1f}s', flush=True)
tag = '' if scale == 1 else f'_t'; d = os.path.join(HERE, 'out', f'{sc}_{ori}{tag}'); os.makedirs(d, exist_ok=True)
for f in fr:
    p = os.path.join(d, f'f{f:04d}.exr' if isinstance(f, int) else f'f{f}.exr')
    if scale == 1 and os.path.exists(p) and '--force' not in sys.argv: continue
    t = time.time(); S.pose(f, ori); t1 = time.time(); render(p + '.tmp.exr'); os.replace(p + '.tmp.exr', p); print(f'FRAME {sc} {ori} {f} pose {t1-t:.1f}s render {time.time()-t1:.1f}s', flush=True)
