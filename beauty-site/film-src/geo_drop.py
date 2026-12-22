"""python geo_drop.py <p|l> a:b,a:b,... [--force] [--out dir]
geo.py for the drop scene, in two layers. Back: one camera ray per motion cell, cast half-way between two film frames and through the liquid
bodies, followed into both frames. Front: the bodies themselves (hanging and falling drop, jet, droplet), followed along their own outline
(liquid.py): Fb = their motion, sd = distance to their outline in px (positive inside). kind 0 = as the scene says, 1 = still, 2 = rippling water"""
import sys, os, math, time, numpy as np
from geo import *
RANGE = 64.; FINE = 2


def settle(d, *fields):
    """fields given where things stand half-way -> where they stand on the straight line between both frames (d = the difference, px)"""
    gh, gw = d.shape[:2]; j, i = np.mgrid[:gh, :gw].astype(np.float32); u, v = i.copy(), j.copy(); L = lambda a: cv2.remap(a.astype(np.float32), u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); d = np.clip(d, -60, 60)
    for _ in range(4): e = L(d); u, v = i - e[..., 0] / TD, j - e[..., 1] / TD
    return [L(q) for q in fields]


def spread(F, ok):  # carries values into the cells that have none, smoothly
    F, w = (F * ok[..., None]).astype(np.float32), ok.astype(np.float32); out, have = F.copy(), ok.copy(); s = 1.
    while not have.all() and s < 200: a, b = cv2.GaussianBlur(F, (0, 0), s), cv2.GaussianBlur(w, (0, 0), s); new = ~have & (b > 2e-3); out[new] = (a / np.maximum(b, 1e-9)[..., None])[new]; have |= new; s *= 1.7
    return out


if __name__ == '__main__':
    from lib import *
    import liquid, scene_drop as S
    o, spec = sys.argv[1:3]; d = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else f'{HERE}/geo'; d = f'{d}/drop_{o}'; os.makedirs(d, exist_ok=True)
    pairs = [p for p in (tuple(float(x) for x in p.split(':')) for p in spec.split(',')) if '--force' in sys.argv or not os.path.exists(f'{d}/{fid(p[0])}-{fid(p[1])}.npz')]
    if not pairs: print('GEO nothing to do'); sys.exit()
    t0 = time.time(); S.SEG = 96; liquid.hook(S); S.build(o); W, H = SIZE[o]; s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = W, H; gw, gh = W // TD, H // TD
    HIDE = ('HAZE', 'BEAM', 'CUTTER', 'SPL'); WET = ('POOL', 'FALL', 'HANG', 'RESID', 'JDROP'); known = {}
    def pose(f):
        liquid.REC.clear(); S.pose(f, o)
        for ob in bpy.data.objects:
            if ob.type in ('MESH', 'CURVE') and (ob.name.split('.')[0] in HIDE or not ob.visible_camera): ob.hide_viewport = True
            elif ob.name.startswith('TIP'): ob.hide_viewport = ob.hide_render
        bpy.context.view_layer.update(); cam = s.camera; known[f] = (np.array(cam.matrix_world), cam.data.lens / 36. * max(W, H), liquid.Shape(S, f)); return bpy.context.evaluated_depsgraph_get()
    for a, b in pairs:
        t = time.time(); [pose(f) for f in (a, b) if f not in known]; (MA, fA, qa), (MB, fB, qb) = known[a], known[b]; dg = pose((a + b) / 2); M, fpx, qm = known[(a + b) / 2]; CA, CB = Vector(MA[:3, 3]), Vector(MB[:3, 3]); R = s.camera.matrix_world.to_3x3(); c = s.camera.matrix_world.translation.copy()
        ray = lambda x, y: (R @ Vector(((x - W / 2) / fpx, -(y - H / 2) / fpx, -1.))).normalized(); name = lambda ob: ob.name.split('.')[0]
        def both(loc, nm, idx):  # -> its places in both frames, does it belong to a body?
            if nm not in WET: q = np.array(loc); return q, q, False
            (pa, bd), (pb, _) = (liquid.trace(loc, nm, qm, q, idx // S.SEG if nm == 'POOL' else None) for q in (qa, qb)); q = np.array(loc); return (2 * q - pb if pb is not None else q) if pa is None else pa, (2 * q - pa if pa is not None else q) if pb is None else pb, bd
        def cast(p, v, far=1e9):  # the first thing that is not a body
            for _ in range(9):
                ok, loc, nrm, idx, ob, _m = s.ray_cast(dg, p, v, distance=far)
                if not ok: return None
                nm = name(ob); pa, pb, bd = both(loc, nm, idx)
                if not bd: return loc, nm, pa, pb
                p = loc + v * 2e-4
            return None
        def shut(p, C): v = C - p; L_ = v.length; v = v / L_; q = cast(p + v * (L_ * .004), v, L_ * .99); return q is not None and q[1] != 'POOL'
        P = np.zeros((2, 2, gh, gw, 3)); NO = np.zeros((2, 2, gh, gw), bool); kind = np.zeros((gh, gw), np.uint8)
        for j in range(gh):
            for i in range(gw):
                v = ray((i + .5) * TD, (j + .5) * TD); q = cast(c, v)
                if (q is None or q[0].z < -.13) and v.z < -1e-4: loc = c + v * (-c.z / v.z); q = (loc, 'POOL', np.array(loc), np.array(loc))  # behind a jet: the calm water
                if q is None: P[:, :, j, i] = np.array(c) + np.array(v) * 60.; continue
                loc, nm, pa, pb = q; P[0, :, j, i] = P[1, :, j, i] = pa, pb
                if nm != 'POOL': NO[0, :, j, i] = NO[1, :, j, i] = shut(loc, CA), shut(loc, CB); continue
                kind[j, i] = 2 if abs(loc.z) >= .012 else 1
                if v.z >= 0: continue
                v2 = Vector((v.x, v.y, -v.z)); o2 = loc + v2 * .006; h = s.ray_cast(dg, o2, v2); far = np.array(o2) + np.array(v2) * 60.; pa, pb, _ = both(h[1], name(h[4]), h[3]) if h[0] else (far, far, False)
                for k, q, C in ((0, pa, CA), (1, pb, CB)):  # the light path camera -> water -> object
                    g = q[2] / max(1e-6, q[2] + C.z); w = Vector((q[0] + (C.x - q[0]) * g, q[1] + (C.y - q[1]) * g, .002)); P[1, k, j, i] = q * [1, 1, -1]; NO[1, k, j, i] = shut(w, C) or shut(Vector(q), w)
        jj, ii = np.mgrid[:gh, :gw]; xm = np.stack([(ii + .5) * TD, (jj + .5) * TD], -1).astype(float); out = {}; inside = lambda x, z: (z > .003) & (x[..., 0] > -2) & (x[..., 0] < W + 2) & (x[..., 1] > -2) & (x[..., 1] < H + 2)
        for k in (0, 1):
            (xA, zA), (xB, zB) = project(P[k, 0], MA, fA, (W, H)), project(P[k, 1], MB, fB, (W, H)); iA, iB = inside(xA, zA), inside(xB, zB); F, vA, vB = centred(xm, xA, xB, iA, iB, (W, H)); _, oA, oB = centred(xm, xA, xB, ~NO[k, 0] | ~iA, ~NO[k, 1] | ~iB, (W, H)); out |= {f'F{k}': F.astype(np.float32), f'vA{k}': vA & oA, f'vB{k}': vB & oB}
        # the front layer, looked at much more finely
        n = TD // FINE; hit = np.zeros((gh * n, gw * n), np.uint8); acc = np.zeros((gh, gw, 5)); seed = np.zeros((gh, gw), bool)
        def probe(y, x):
            loc = s.ray_cast(dg, c, ray((x + .5) * FINE, (y + .5) * FINE))
            if not loc[0] or name(loc[4]) not in WET: return False
            pa, pb, bd = both(loc[1], name(loc[4]), loc[3])
            if bd: hit[y, x] = 1; (ua, _), (ub, _) = project(pa, MA, fA, (W, H)), project(pb, MB, fB, (W, H)); acc[y // n, x // n] += [*ua, *ub, 1]
            return bd
        for j in range(gh):
            for i in range(gw): seed[j, i] = probe(j * n + n // 2, i * n + n // 2)
        hit[:] = 0; acc[:] = 0; todo = cv2.dilate(seed.astype(np.uint8), np.ones((3, 3), np.uint8)); done = np.zeros_like(todo)
        while (todo > done).any():  # grows until the whole outline is inside
            for j, i in np.argwhere(todo > done):
                for y in range(j * n, j * n + n):
                    for x in range(i * n, i * n + n): probe(y, x)
            done = todo.copy(); full = acc[..., 4] > 0; todo = np.maximum(done, cv2.dilate(full.astype(np.uint8), np.ones((3, 3), np.uint8)))
        if hit.sum() > 40:
            full = acc[..., 4] > 0; u = acc[..., :4] / np.maximum(acc[..., 4:], 1); at = np.stack([(ii + .5) * TD, (jj + .5) * TD], -1); own = np.zeros((gh, gw, 2)); yy, xx = np.nonzero(hit); np.add.at(own, (yy // n, xx // n), np.stack([(xx + .5) * FINE, (yy + .5) * FINE], -1)); own /= np.maximum(acc[..., 4:], 1)
            Fb = spread(u[..., 2:] - u[..., :2], full); mv = spread((u[..., 2:] + u[..., :2]) / 2 - own, full); D = (cv2.distanceTransform(hit, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - hit, cv2.DIST_L2, 5)) * FINE; D -= np.sign(D) * FINE / 2
            sd = cv2.remap(D.astype(np.float32), ((ii + .5) * n - .5).astype(np.float32), ((jj + .5) * n - .5).astype(np.float32), cv2.INTER_LINEAR); Fb, sd = settle(mv, Fb, sd); out |= dict(Fb=Fb.astype(np.float32), sd=np.clip(sd, -RANGE, RANGE).astype(np.float32))
        np.savez(f'{d}/{fid(a)}-{fid(b)}.npz', kind=kind, cap=np.zeros((0, 5)), wl=0., **out); print(f'GEO drop {o} {a:g}>{b:g} body {hit.mean()*100:.1f}% moves {np.abs(out["Fb"][out["sd"] > 0]).max() if "sd" in out else 0:.0f}px, back max {np.abs(out["F0"]).max():.0f}px one-sided {(~(out["vA0"] & out["vB0"])).mean()*100:.0f}% {time.time()-t:.1f}s', flush=True)
    print(f'GEO DONE drop {o} {len(pairs)} pairs {time.time()-t0:.0f}s')
