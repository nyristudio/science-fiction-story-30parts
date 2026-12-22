"""python geo.py <scene> <p|l> a:b,a:b,...        (or --chain 0,4,8,12  = neighbouring pairs of a list)
True motion from the scene itself. For every pair of film frames one camera ray per motion cell is cast at the moment half-way between
them; the point it hits (also on the moving silk, and mirrored in still water) is followed into both frames, together with the question
whether it can be seen there. -> geo/<scene>_<orient>/<id>-<id>.npz: F0 vA0 vB0 (direct), F1 vA1 vB1 (mirrored), drop (falling drop)"""
import sys, os, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); TD = 10; SIZE = {'p': (720, 1280), 'l': (1440, 602)}
fid = lambda f: f'{int(round(float(f) * 4)):03d}'


def project(P, M, fpx, wh):  # world points -> pixels, and depth in front of the camera
    q = (P - M[:3, 3]) @ M[:3, :3]; z = -q[..., 2]; zz = np.maximum(z, 1e-3); return np.stack([wh[0] / 2 + q[..., 0] / zz * fpx, wh[1] / 2 - q[..., 1] / zz * fpx], -1), z


def blur(z, cam, fpx):  # how far (px) a thing at depth z is smeared by the lens
    d = cam.data.dof; return fpx * cam.data.lens / 1000 / (2 * d.aperture_fstop) * np.abs(1 / d.focus_distance - 1 / np.maximum(z, 1e-3)) if d.use_dof else np.zeros_like(z)


def shifted(a, dy, dx): return np.roll(np.pad(a, 5, 'edge'), (-dy, -dx), (0, 1))[5:-5, 5:-5]


def fringe(z, c):
    """cells next to something nearer whose soft edge spills over them -> index of that nearer cell, else their own"""
    idx = np.arange(z.size).reshape(z.shape); who = idx.copy(); best = np.full(z.shape, 1e9)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx or dy: d = max(0., math.hypot(dx, dy) * TD - TD * .5); m = (shifted(z, dy, dx) < .9 * z) & (d < np.clip(shifted(c, dy, dx) * .95 + 6, 16, 42)) & (d < best); best[m] = d; who[m] = shifted(idx, dy, dx)[m]
    return who


def spoilt(x, z, zmap, cmap):
    """how much is the place x (px, depth z) of a film frame touched by the soft edge of something nearer? 0 = clean, 1 = right at the edge"""
    gh, gw = zmap.shape; i, j = np.clip(np.floor(x[..., 0] / TD), 0, gw - 1).astype(int), np.clip(np.floor(x[..., 1] / TD), 0, gh - 1).astype(int); out = np.zeros(z.shape)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            a, b = np.clip(j + dy, 0, gh - 1), np.clip(i + dx, 0, gw - 1); d = np.hypot((b + .5) * TD - x[..., 0], (a + .5) * TD - x[..., 1]) - TD * .5; out = np.maximum(out, np.where(zmap[a, b] < .9 * z, np.clip(1 - np.maximum(d, 0) / np.clip(cmap[a, b] * 1.1, 8, 46), 0, 1), 0))
    return out


def centred(xm, xA, xB, vA, vB, wh, extra=()):
    """motion map in the coordinates the page's shader uses: a point stands at (xA+xB)/2 when t = .5"""
    F = xB - xA; F = np.where(vB[..., None], F, 2 * (xm - xA)); F = np.where(vA[..., None], F, 2 * (xB - xm)); lone = ~(vA & vB)
    xc = np.where(lone[..., None], xm, (xA + xB) / 2); n = np.linalg.norm(F, axis=-1, keepdims=True); F = F * np.minimum(1, 520 / np.maximum(n, 1e-6)); d = (xc - xm).astype(np.float32); d = np.clip(d, -60, 60)
    gh, gw = F.shape[:2]; j, i = np.mgrid[:gh, :gw].astype(np.float32); u, v = i.copy(), j.copy(); L = lambda a, m=cv2.INTER_LINEAR: cv2.remap(a.astype(np.float32), u, v, m, borderMode=cv2.BORDER_REPLICATE)
    for _ in range(4): e = L(d); u, v = i - e[..., 0] / TD, j - e[..., 1] / TD
    more = tuple(L(q) for q in extra); return (L(F), L(vA, cv2.INTER_NEAREST) > .5, L(vB, cv2.INTER_NEAREST) > .5) + more


if __name__ == '__main__':
    import importlib, time
    from lib import *
    sc, o, spec = sys.argv[1:4]
    if spec == '--chain': q = [float(x) for x in sys.argv[4].split(',')]; pairs = list(zip(q, q[1:]))
    else: pairs = [tuple(float(x) for x in p.split(':')) for p in spec.split(',')]
    d = f"{HERE}/{sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'geo'}/{sc}_{o}"; os.makedirs(d, exist_ok=True); pairs = [p for p in pairs if '--force' in sys.argv or not os.path.exists(f'{d}/{fid(p[0])}-{fid(p[1])}.npz')]
    if not pairs: print('GEO nothing to do'); sys.exit()
    S = importlib.import_module('scene_' + sc); t0 = time.time(); S.build(o); W, H = SIZE[o]; s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = W, H
    HIDE = ('HAZE', 'BEAM', 'CUTTER', 'FLAME', 'FALL'); MIR = ('WATER', 'POOL', 'FLOOR'); silk = S.W.get('silk'); gw, gh = W // TD, H // TD; seen = {}
    if silk:
        for m in silk.modifiers: m.show_viewport = False
    def hide():
        for ob in bpy.data.objects:
            if ob.type in ('MESH', 'CURVE') and (ob.name.split('.')[0] in HIDE or not ob.visible_camera or ob.hide_render): ob.hide_viewport = True
            elif ob.name.startswith('SILK'): ob.hide_viewport = ob.hide_render
    def coords():
        if not silk: return None
        co = np.empty(len(silk.data.vertices) * 3, np.float32); silk.data.vertices.foreach_get('co', co); return co.reshape(-1, 3)
    def view(f):  # camera (and silk) of a film frame
        if f not in seen:
            S.pose(f, o); bpy.context.view_layer.update(); c = s.camera; seen[f] = (np.array(c.matrix_world), c.data.lens / 36. * max(W, H), coords(), {ob.name: np.array(ob.matrix_world) for ob in bpy.data.objects if ob.type in ('MESH', 'CURVE')})
        return seen[f]
    maps = {}
    def depths(f):  # what the camera sees in a film frame: depth and lens blur on the cell grid
        if f not in maps:
            S.pose(f, o); hide(); dg = bpy.context.evaluated_depsgraph_get(); cam = s.camera; fpx = cam.data.lens / 36. * max(W, H); R = cam.matrix_world.to_3x3(); c = cam.matrix_world.translation.copy(); ax = -(R @ Vector((0, 0, 1))); z = np.full((gh, gw), 60.)
            for j in range(gh):
                for i in range(gw):
                    ok, loc, *_ = s.ray_cast(dg, c, R @ Vector((((i + .5) * TD - W / 2) / fpx, -((j + .5) * TD - H / 2) / fpx, -1.)).normalized())
                    if ok: z[j, i] = (loc - c).dot(ax)
            maps[f] = (z, blur(z, cam, fpx))
        return maps[f]
    for a, b in pairs:
        t = time.time(); (MA, fA, cA, WA), (MB, fB, cB, WB) = view(a), view(b); m = (a + b) / 2; S.pose(m, o); hide(); dg = bpy.context.evaluated_depsgraph_get(); cam = s.camera; M = np.array(cam.matrix_world); fpx = cam.data.lens / 36. * max(W, H); co = coords()
        R = cam.matrix_world.to_3x3(); c = cam.matrix_world.translation.copy(); CA, CB = Vector(MA[:3, 3]), Vector(MB[:3, 3]); PA = np.zeros((2, gh, gw, 3)); PB = np.zeros((2, gh, gw, 3)); OA = np.zeros((2, gh, gw), bool); OB = np.zeros((2, gh, gw), bool); kind = np.zeros((gh, gw), np.uint8); miss = np.zeros((gh, gw), bool); zm = np.full((gh, gw), 60.); cloth = np.zeros((gh, gw), bool); axis = -(R @ Vector((0, 0, 1)))
        def follow(loc, idx, ob):  # where the hit point stands in both frames
            if silk and ob.name.startswith('SILK'):
                q = np.array(silk.data.polygons[idx].vertices[:]); g = np.linalg.norm(co[q] - np.array(loc), axis=1); q = np.delete(q, int(np.argmax(g))) if len(q) > 3 else q
                w = np.clip(np.linalg.lstsq(np.vstack([co[q].astype(np.float64).T, np.ones(3)]), np.append(np.array(loc), 1.), rcond=None)[0], -.5, 1.5); return w @ cA[q], w @ cB[q]
            if sc != 'drop' and ob.name in WA and ob.name in WB and np.abs(WA[ob.name] - WB[ob.name]).max() > 1e-5: q = np.linalg.inv(np.array(ob.matrix_world)) @ np.array([*loc, 1.]); return (WA[ob.name] @ q)[:3], (WB[ob.name] @ q)[:3]  # things that turn or travel
            return np.array(loc), np.array(loc)
        def blocked(p, C):
            v = C - p; L_ = v.length; v = v / L_; return s.ray_cast(dg, p + v * L_ * .004, v, distance=L_ * .99)[0]
        for j in range(gh):
            for i in range(gw):
                v = R @ Vector((((i + .5) * TD - W / 2) / fpx, -((j + .5) * TD - H / 2) / fpx, -1.)); v.normalize(); ok, loc, nrm, idx, ob, _ = s.ray_cast(dg, c, v)
                if not ok: PA[:, j, i] = PB[:, j, i] = np.array(c) + np.array(v) * 60.; miss[j, i] = True; continue
                zm[j, i] = (loc - c).dot(axis); PA[0, j, i], PB[0, j, i] = follow(loc, idx, ob); OA[0, j, i], OB[0, j, i] = (False, False) if silk else (blocked(loc, CA), blocked(loc, CB)); PA[1, j, i], PB[1, j, i], OA[1, j, i], OB[1, j, i] = PA[0, j, i], PB[0, j, i], OA[0, j, i], OB[0, j, i]
                nm = ob.name.split('.')[0]
                cloth[j, i] = nm == 'SILK'
                if nm in ('SPL', 'JDROP', 'HANG', 'RESID') or (nm == 'POOL' and abs(loc.z) >= .012): kind[j, i] = 2  # liquid that changes shape
                elif nm in MIR and v.z < 0 and not silk:
                    kind[j, i] = 1; v2 = Vector((v.x, v.y, -v.z)); o2 = loc + v2 * .004; ok2, l2, _, i2, ob2, _ = s.ray_cast(dg, o2, v2); qa, qb = follow(l2, i2, ob2) if ok2 else (np.array(o2) + np.array(v2) * 60.,) * 2; OA[1, j, i] = OB[1, j, i] = False
                    if ok2:  # the light path camera -> water -> object in the other two frames
                        for q, C, O in ((qa, CA, OA), (qb, CB, OB)):
                            z = q[2] / max(1e-6, q[2] + C.z); w = Vector((q[0] + (C.x - q[0]) * z, q[1] + (C.y - q[1]) * z, .002)); O[1, j, i] = blocked(w, C) or blocked(l2, w)
                    PA[1, j, i], PB[1, j, i] = qa * [1, 1, -1], qb * [1, 1, -1]
        if silk:
            who = fringe(zm, blur(zm, cam, fpx)); DA, DB = depths(a), depths(b)
            for f, C, P, O in ((a, CA, PA, OA), (b, CB, PB, OB)):
                S.pose(f, o); hide(); dg = bpy.context.evaluated_depsgraph_get()
                for j in range(gh):
                    for i in range(gw):
                        if not miss[j, i]: O[0, j, i] = O[1, j, i] = blocked(Vector(P[0, j, i]), C)
        jj, ii = np.mgrid[:gh, :gw]; xm = np.stack([(ii + .5) * TD, (jj + .5) * TD], -1).astype(float); out = {}
        for k in (0, 1):
            xA, zA = project(PA[k], MA, fA, (W, H)); xB, zB = project(PB[k], MB, fB, (W, H)); inside = lambda x, z: (z > .003) & (x[..., 0] > -2) & (x[..., 0] < W + 2) & (x[..., 1] > -2) & (x[..., 1] < H + 2)
            iA, iB = inside(xA, zA), inside(xB, zB)
            if silk:  # soft edges travel with the thing they belong to, the background behind them comes from the frame where it is clean
                own = who == np.arange(who.size).reshape(who.shape); lA, lB = np.where(OA[k], 2., spoilt(xA, zA, *DA)) + 3. * ~iA, np.where(OB[k], 2., spoilt(xB, zB, *DB)) + 3. * ~iB; OA[k], OB[k] = lA > lB + .06, lB > lA + .06  # the cleaner frame wins
                f = lambda q: q.reshape(-1, *q.shape[2:])[who.ravel()].reshape(q.shape); FF = f(xB - xA); dd = np.clip(f((xA + xB) / 2 - xm), -60, 60); hA, hB = f(OA[k]), f(OB[k]); xA, xB = np.where(own[..., None], xA, xm + dd - FF / 2), np.where(own[..., None], xB, xm + dd + FF / 2); OA[k], OB[k] = np.where(own, OA[k], hA), np.where(own, OB[k], hB); iA, iB = inside(xA, 1.), inside(xB, 1.)
                extra = tuple(np.where(own, q, f(q)).astype(np.float32) for q in (cloth * 1.,))
            else: extra = ()
            F, vA, vB, *ex = centred(xm, xA, xB, iA, iB, (W, H), extra); kind = np.where(ex[0] > .02, 2, kind).astype(np.uint8) if ex else kind  # silk (and its soft edge) is followed in the pictures
            _, oA, oB = centred(xm, xA, xB, ~OA[k] | ~iA, ~OB[k] | ~iB, (W, H)); out |= {f'F{k}': F.astype(np.float32), f'vA{k}': vA & oA, f'vB{k}': vB & oB}
        cap = np.zeros((0, 5)); wl = 0.
        if sc == 'drop' and S.F_REL <= a and b < S.F_IMP + 1:
            r = S.fluid.RD * 1.1; za, zb = S.fall(a)[0], S.fall(b)[0]; rows = []
            for g in (1, -1): A0, B0, A1, B1 = [project(np.array([0, 0, z]), M_, f_, (W, H))[0] for z, M_, f_ in ((g * za, MA, fA), (g * zb, MB, fB), (g * za + r, MA, fA), (g * zb + r, MB, fB))]; rows.append([*A0, *B0, max(np.hypot(*(A1 - A0)), np.hypot(*(B1 - B0)))])
            cap = np.array(rows); wl = (project(np.zeros(3), MA, fA, (W, H))[0][1] + project(np.zeros(3), MB, fB, (W, H))[0][1]) / 2
        np.savez(f'{d}/{fid(a)}-{fid(b)}.npz', kind=kind, cap=cap, wl=wl, **out); print(f'GEO {sc} {o} {a}>{b} max {np.abs(out["F0"]).max():.0f}px one-sided {(~(out["vA0"] & out["vB0"])).mean()*100:.0f}% {time.time()-t:.1f}s', flush=True)
    print(f'GEO DONE {sc} {o} {len(pairs)} pairs {time.time()-t0:.0f}s')
