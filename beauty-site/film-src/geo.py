"""python geo.py <scene> <p|l> a:b,a:b,...        (or --chain 0,4,8,12  = neighbouring pairs of a list)
True motion from the scene itself. For every pair of film frames one camera ray per motion cell is cast at the moment half-way between
them; the point it hits (also on the moving silk, and mirrored in still water) is followed into both frames, together with the question
whether it can be seen there. -> geo/<scene>_<orient>/<id>-<id>.npz: F0 vA0 vB0 (direct), F1 vA1 vB1 (mirrored), drop (falling drop)"""
import sys, os, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); TD = 10; SIZE = {'p': (720, 1280), 'l': (1440, 602)}
fid = lambda f: f'{int(round(float(f) * 4)):03d}'


def project(P, M, fpx, wh):  # world points -> pixels, and depth in front of the camera
    q = (P - M[:3, 3]) @ M[:3, :3]; z = -q[..., 2]; zz = np.maximum(z, 1e-3); return np.stack([wh[0] / 2 + q[..., 0] / zz * fpx, wh[1] / 2 - q[..., 1] / zz * fpx], -1), z


def centred(xm, xA, xB, vA, vB, wh):
    """motion map in the coordinates the page's shader uses: a point stands at (xA+xB)/2 when t = .5"""
    F = xB - xA; F = np.where(vB[..., None], F, 2 * (xm - xA)); F = np.where(vA[..., None], F, 2 * (xB - xm)); lone = ~(vA & vB)
    xc = np.where(lone[..., None], xm, (xA + xB) / 2); n = np.linalg.norm(F, axis=-1, keepdims=True); F = F * np.minimum(1, 520 / np.maximum(n, 1e-6)); d = (xc - xm).astype(np.float32); d = np.clip(d, -60, 60)
    gh, gw = F.shape[:2]; j, i = np.mgrid[:gh, :gw].astype(np.float32); u, v = i.copy(), j.copy(); L = lambda a, m=cv2.INTER_LINEAR: cv2.remap(a.astype(np.float32), u, v, m, borderMode=cv2.BORDER_REPLICATE)
    for _ in range(4): e = L(d); u, v = i - e[..., 0] / TD, j - e[..., 1] / TD
    return L(F), L(vA, cv2.INTER_NEAREST) > .5, L(vB, cv2.INTER_NEAREST) > .5


if __name__ == '__main__':
    import importlib, time
    from lib import *
    sc, o, spec = sys.argv[1:4]
    if spec == '--chain': q = [float(x) for x in sys.argv[4].split(',')]; pairs = list(zip(q, q[1:]))
    else: pairs = [tuple(float(x) for x in p.split(':')) for p in spec.split(',')]
    d = f'{HERE}/geo/{sc}_{o}'; os.makedirs(d, exist_ok=True); pairs = [p for p in pairs if '--force' in sys.argv or not os.path.exists(f'{d}/{fid(p[0])}-{fid(p[1])}.npz')]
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
            S.pose(f, o); bpy.context.view_layer.update(); c = s.camera; seen[f] = (np.array(c.matrix_world), c.data.lens / 36. * max(W, H), coords())
        return seen[f]
    for a, b in pairs:
        t = time.time(); (MA, fA, cA), (MB, fB, cB) = view(a), view(b); m = (a + b) / 2; S.pose(m, o); hide(); dg = bpy.context.evaluated_depsgraph_get(); cam = s.camera; M = np.array(cam.matrix_world); fpx = cam.data.lens / 36. * max(W, H); co = coords()
        R = cam.matrix_world.to_3x3(); c = cam.matrix_world.translation.copy(); CA, CB = Vector(MA[:3, 3]), Vector(MB[:3, 3]); PA = np.zeros((2, gh, gw, 3)); PB = np.zeros((2, gh, gw, 3)); OA = np.zeros((2, gh, gw), bool); OB = np.zeros((2, gh, gw), bool); kind = np.zeros((gh, gw), np.uint8)
        def follow(loc, idx, ob):  # where the hit point stands in both frames
            if silk and ob.name.startswith('SILK'):
                q = np.array(silk.data.polygons[idx].vertices[:]); g = np.linalg.norm(co[q] - np.array(loc), axis=1); q = np.delete(q, int(np.argmax(g))) if len(q) > 3 else q
                w = np.clip(np.linalg.lstsq(np.vstack([co[q].astype(np.float64).T, np.ones(3)]), np.append(np.array(loc), 1.), rcond=None)[0], -.5, 1.5); return w @ cA[q], w @ cB[q]
            return np.array(loc), np.array(loc)
        def blocked(p, C):
            v = C - p; L_ = v.length; v = v / L_; return s.ray_cast(dg, p + v * L_ * .004, v, distance=L_ * .99)[0]
        for j in range(gh):
            for i in range(gw):
                v = R @ Vector((((i + .5) * TD - W / 2) / fpx, -((j + .5) * TD - H / 2) / fpx, -1.)); v.normalize(); ok, loc, nrm, idx, ob, _ = s.ray_cast(dg, c, v)
                if not ok: PA[:, j, i] = PB[:, j, i] = np.array(c) + np.array(v) * 60.; continue
                PA[0, j, i], PB[0, j, i] = follow(loc, idx, ob); OA[0, j, i], OB[0, j, i] = blocked(loc, CA), blocked(loc, CB); PA[1, j, i], PB[1, j, i], OA[1, j, i], OB[1, j, i] = PA[0, j, i], PB[0, j, i], OA[0, j, i], OB[0, j, i]
                nm = ob.name.split('.')[0]
                if nm in ('SPL', 'JDROP', 'HANG', 'RESID') or (nm == 'POOL' and abs(loc.z) >= .012): kind[j, i] = 2  # liquid that changes shape
                elif nm in MIR and v.z < 0:
                    kind[j, i] = 1; v2 = Vector((v.x, v.y, -v.z)); o2 = loc + v2 * .004; ok2, l2, _, i2, ob2, _ = s.ray_cast(dg, o2, v2); qa, qb = follow(l2, i2, ob2) if ok2 else (np.array(o2) + np.array(v2) * 60.,) * 2; OA[1, j, i] = OB[1, j, i] = False
                    if ok2:  # the light path camera -> water -> object in the other two frames
                        for q, C, O in ((qa, CA, OA), (qb, CB, OB)):
                            z = q[2] / max(1e-6, q[2] + C.z); w = Vector((q[0] + (C.x - q[0]) * z, q[1] + (C.y - q[1]) * z, .002)); O[1, j, i] = blocked(w, C) or blocked(l2, w)
                    PA[1, j, i], PB[1, j, i] = qa * [1, 1, -1], qb * [1, 1, -1]
        jj, ii = np.mgrid[:gh, :gw]; xm = np.stack([(ii + .5) * TD, (jj + .5) * TD], -1).astype(float); out = {}
        for k in (0, 1):
            xA, zA = project(PA[k], MA, fA, (W, H)); xB, zB = project(PB[k], MB, fB, (W, H)); inside = lambda x, z: (z > .003) & (x[..., 0] > -2) & (x[..., 0] < W + 2) & (x[..., 1] > -2) & (x[..., 1] < H + 2)
            iA, iB = inside(xA, zA), inside(xB, zB); F, vA, vB = centred(xm, xA, xB, iA, iB, (W, H)); _, oA, oB = centred(xm, xA, xB, ~OA[k] | ~iA, ~OB[k] | ~iB, (W, H)); out |= {f'F{k}': F.astype(np.float32), f'vA{k}': vA & oA, f'vB{k}': vB & oB}
        cap = np.zeros((0, 5)); wl = 0.
        if sc == 'drop' and S.F_REL <= a and b < S.F_IMP + 1:
            r = S.fluid.RD * 1.1; za, zb = S.fall(a)[0], S.fall(b)[0]; rows = []
            for g in (1, -1): A0, B0, A1, B1 = [project(np.array([0, 0, z]), M_, f_, (W, H))[0] for z, M_, f_ in ((g * za, MA, fA), (g * zb, MB, fB), (g * za + r, MA, fA), (g * zb + r, MB, fB))]; rows.append([*A0, *B0, max(np.hypot(*(A1 - A0)), np.hypot(*(B1 - B0)))])
            cap = np.array(rows); wl = (project(np.zeros(3), MA, fA, (W, H))[0][1] + project(np.zeros(3), MB, fB, (W, H))[0][1]) / 2
        np.savez(f'{d}/{fid(a)}-{fid(b)}.npz', kind=kind, cap=cap, wl=wl, **out); print(f'GEO {sc} {o} {a}>{b} max {np.abs(out["F0"]).max():.0f}px one-sided {(~(out["vA0"] & out["vB0"])).mean()*100:.0f}% {time.time()-t:.1f}s', flush=True)
    print(f'GEO DONE {sc} {o} {len(pairs)} pairs {time.time()-t0:.0f}s')
