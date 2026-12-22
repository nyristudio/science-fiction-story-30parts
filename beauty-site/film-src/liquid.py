"""The liquid of the drop scene, followed along its own outline. Every moment has an outline (r, z) around the axis; a point keeps its place
on the part it belongs to: falling drop, hanging drop, bulb on the jet (later a free droplet), cone, ring of the crater, calm water."""
import math, numpy as np
R0 = .34; REC = {}
cum = lambda P: np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]


def hook(S):  # writes down the outlines while the scene is posed
    L0, P0, Q0 = S.lathe, S.fluid.profile, S.sphere
    def lathe(name, prof, *a, **k): REC.setdefault(name, []).append(np.array(prof, float)); return L0(name, prof, *a, **k)
    def profile(*a, **k): out = P0(*a, **k); REC['POOL'] = [np.array(out[0], float)]; return out
    def sphere(name, r, loc, *a, **k): REC.setdefault(name, []).append(np.array([*loc, r], float)); return Q0(name, r, loc, *a, **k)
    S.lathe, S.fluid.profile, S.sphere = lathe, profile, sphere


class Shape:
    def __init__(q, S, f):  # call right after S.pose(f)
        q.f, q.tau = f, S.tau(f); m = q.main = REC['POOL'][0]; q.s = cum(m); r = m[:, 0]; q.fall = S.fall(f)[0] if S.F_REL < f < S.F_IMP + 1 else None; one = lambda n: REC[n][0] if REC.get(n) else None
        q.hang, q.resid, q.ball, q.free, q.spl = one('HANG'), one('RESID'), one('FALL'), [p[::-1] if p[0, 1] < p[-1, 1] else p for p in REC.get('JDROP', [])], REC.get('SPL', []); q.RD = S.fluid.RD
        run = np.maximum.accumulate(r); back = np.flatnonzero((r < run * .94) & (r < .1)); q.neck = None
        if len(back) and q.fall is None: k = back[0]; j = k + np.argmax(r[k:] > run[k]); q.neck = k + int(np.argmin(r[k:j])) if j > k else None
        q.H = float(S.fluid.jet(max(q.tau, 0))[1]); t = q.tau; w = .030 + .030 * S.fluid.sm(.1, .2, t) + .02 * (1 - S.fluid.sm(.034, .06, t)); a = q.neck or 0
        q.base = a + int(np.argmax(r[a:] >= 2.3 * w)); q.far = int(np.argmax(r >= R0)); k = (r > .02) & (r < R0); q.rim = int(np.flatnonzero(k)[np.argmax(m[k, 1])])
        q.state = 'free' if q.free else 'tied' if q.neck else 'none'; q.jet = q.H > .012
    def at(q, s): return np.array([np.interp(s, q.s, q.main[:, 0]), np.interp(s, q.s, q.main[:, 1])])


def along(P, u): c = cum(P); return np.array([np.interp(u * c[-1], c, P[:, 0]), np.interp(u * c[-1], c, P[:, 1])])
def place(P, r, z):  # how far along the outline P (0..1) is the point (r, z)?
    c = cum(P); a, b = P[:-1], P[1:]; d = b - a; t = np.clip(((r - a[:, 0]) * d[:, 0] + (z - a[:, 1]) * d[:, 1]) / np.maximum(1e-12, (d ** 2).sum(1)), 0, 1); e = np.hypot(a[:, 0] + t * d[:, 0] - r, a[:, 1] + t * d[:, 1] - z); k = int(e.argmin()); return (c[k] + t[k] * (c[k + 1] - c[k])) / c[-1]


def trace(loc, nm, m, f, ring=None):
    """the point loc on part nm of the half-way moment m -> (point at the moment f or None if it is not there, belongs to a body?)"""
    x, y, z = loc; r = math.hypot(x, y); co, si = (x / r, y / r) if r > 1e-9 else (1., 0.); put = lambda q: np.array([q[0] * co, q[0] * si, q[1]]); here = np.array([x, y, z])
    if nm == 'SPL':
        c = min(m.spl, key=lambda c: np.linalg.norm(c[:3] - here)); a = math.atan2(c[1], c[0]); s = [d for d in f.spl if abs((math.atan2(d[1], d[0]) - a + math.pi) % (2 * math.pi) - math.pi) < 2e-3]; return (here - c[:3] + s[0][:3] if s else None), True
    if nm == 'RESID': return (put(along(f.resid, place(m.resid, r, z))) if f.resid is not None else None), True
    if nm == 'FALL':
        if f.ball is not None: return put(along(f.ball, place(m.ball, r, z))), True
        if f.fall is not None: return here + [0, 0, f.fall - m.fall], True
        return (here + [0, 0, f.hang[:, 1].min() - (m.ball[:, 1].min())] if f.hang is not None else None), True
    if nm == 'HANG':
        if f.hang is not None: return put(along(f.hang, place(m.hang, r, z))), True
        return here + [0, 0, f.ball[:, 1].min() - m.hang[:, 1].min()], True
    if nm == 'JDROP':
        P = min(m.free, key=lambda P: abs(P[:, 1].mean() - z)); u = place(P, r, z)
        if f.free: return put(along(min(f.free, key=lambda Q: abs(Q[:, 1].mean() - P[:, 1].mean())), u)), True
        return (put(along(f.main[:f.neck + 1], u)) if f.neck else None), True
    # the pool itself
    k = min(max(int(ring), 0), len(m.main) - 2); a, b = m.main[k], m.main[k + 1]; d = b - a; s = m.s[k] + np.clip(((r - a[0]) * d[0] + (z - a[1]) * d[1]) / max(1e-12, d @ d), 0, 1) * (m.s[k + 1] - m.s[k])
    if m.fall is not None and z > .003 and math.hypot(r, z - m.fall) < m.RD * 1.12: return (here + [0, 0, f.fall - m.fall] if f.fall is not None else None), True
    if r >= R0 and k >= m.far: return np.array([x, y, np.interp(r, f.main[f.far:, 0], f.main[f.far:, 1])]), False
    if m.jet or f.jet:
        kn = [0, m.base, m.far]; kf = [0, f.base, f.far]
        if m.state == 'tied' and s < m.s[m.neck]:
            u = s / m.s[m.neck]
            if f.state == 'free': return put(along(f.free[0], u)), True
            if f.neck: return put(along(f.main[:f.neck + 1], u)), True
        if f.state == 'tied' and m.state != 'none': kf[0] = f.neck
        if m.state == 'tied' and f.state != 'none': kn[0] = m.neck
    else: kn, kf = [0, m.rim, m.far], [0, f.rim, f.far]
    i = 0 if s < m.s[kn[1]] else 1; u = np.clip((s - m.s[kn[i]]) / max(1e-9, m.s[kn[i + 1]] - m.s[kn[i]]), 0, 1); return put(f.at(f.s[kf[i]] + u * (f.s[kf[i + 1]] - f.s[kf[i]]))), bool(m.jet and i == 0 and z - m.main[m.base, 1] > .005)


if __name__ == '__main__':  # the outlines' landmarks over time
    import types, sys; sys.path.insert(0, '.')
    import scene_drop as S
    S.bpy.context.scene; hook(S); S.SEG = 32; S.build('p')
    for f in [9, 9.5, 12, 16.5, 16.75, 17, 17.5, 18, 18.5, 19, 20, 21, 22, 22.5, 23, 23.5, 24, 25, 26, 28, 30, 32, 33, 34, 35, 36, 38, 39, 39.5, 40, 41, 42, 44]:
        REC.clear(); S.pose(f, 'p'); q = Shape(S, f); m = q.main; print(f'{f:5g} tau {q.tau:.4f} H {q.H:.3f} {q.state:5} neck {q.neck} top {m[0,1]:.3f} base r {m[q.base,0]:.3f} z {m[q.base,1]:.3f} rim r {m[q.rim,0]:.3f} z {m[q.rim,1]:.3f} free {[round(float(p[0,1]),3) for p in q.free]} fall {q.fall if q.fall is None else round(q.fall,3)} spl {len(q.spl)}')
