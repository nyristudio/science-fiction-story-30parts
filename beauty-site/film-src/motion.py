"""Motion between two graded frames: dense flow, helped by a global camera-move estimate, best candidate wins."""
import cv2, numpy as np
gray = lambda x: cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)


def warp(img, F):  # A pulled along A->B flow, compared with B
    h, w = img.shape[:2]; yy, xx = np.mgrid[:h, :w].astype(np.float32)
    f = F.astype(np.float32); f = cv2.remap(f, xx - f[..., 0], yy - f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.remap(img, xx - f[..., 0], yy - f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def db(a, b):
    m = 12; return float(10 * np.log10(255 ** 2 / max(1e-3, np.mean((a[m:-m, m:-m].astype(np.float32) - b[m:-m, m:-m]) ** 2))))


def camera(X, Y):  # homography from features, None when the picture has too little structure
    s = cv2.SIFT_create(3000, contrastThreshold=.012); k1, d1 = s.detectAndCompute(X, None); k2, d2 = s.detectAndCompute(Y, None)
    if d1 is None or d2 is None or len(k1) < 12 or len(k2) < 12: return None
    m = [a for a, b in (q for q in cv2.BFMatcher().knnMatch(d1, d2, k=2) if len(q) == 2) if a.distance < .78 * b.distance]
    if len(m) < 12: return None
    P, Q = np.float32([k1[i.queryIdx].pt for i in m]), np.float32([k2[i.trainIdx].pt for i in m]); M, ok = cv2.estimateAffine2D(P, Q, method=cv2.RANSAC, ransacReprojThreshold=3.)
    if M is None or ok.sum() < 10: return None
    h, w = X.shape; yy, xx = np.mgrid[:h, :w].astype(np.float32); return np.stack([M[0, 0] * xx + M[0, 1] * yy + M[0, 2] - xx, M[1, 0] * xx + M[1, 1] * yy + M[1, 2] - yy], -1).astype(np.float32)


def flow(a, b, q=10, s=.5):
    """returns coarse A->B flow in full-res pixels, plus dB of the warped and of the unwarped picture against B"""
    small = [cv2.resize(i, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for i in (a, b)]; X, Y = [cv2.createCLAHE(3., (8, 8)).apply(gray(i)) for i in small]; h, w = X.shape
    def dis(init=None, fine=1, patch=8):
        d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(fine); d.setPatchSize(patch); d.setPatchStride(patch // 2); d.setVariationalRefinementIterations(8); d.setGradientDescentIterations(40)
        return d.calc(X, Y, None if init is None else init.copy())
    def coarse():  # very blurred pictures: long, soft moves
        k = .25; Xs, Ys = [cv2.GaussianBlur(cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 2) for i in (X, Y)]
        return cv2.resize(cv2.calcOpticalFlowFarneback(Xs, Ys, None, .5, 5, 25, 6, 7, 1.5, cv2.OPTFLOW_FARNEBACK_GAUSSIAN), (w, h)) / k
    C = {'dis': dis(), 'dis12': dis(patch=12)}; g = camera(X, Y); c = coarse(); C['soft'] = c; C['soft+'] = dis(c)
    if g is not None: C['cam'] = g; C['cam+'] = dis(g)
    best = None; t = .5; A, B = [cv2.resize(i, None, fx=t, fy=t, interpolation=cv2.INTER_AREA) for i in small]
    for n, F in C.items():
        F = np.stack([cv2.medianBlur(F[..., k].astype(np.float32), 5) for k in (0, 1)], -1); T = cv2.resize(cv2.GaussianBlur(F, (0, 0), 2), (a.shape[1] // q, a.shape[0] // q), interpolation=cv2.INTER_AREA) / s
        f = cv2.resize(T, (A.shape[1], A.shape[0]), interpolation=cv2.INTER_LINEAR) * s * t; p = db(warp(A, f), B)
        if best is None or p > best[1]: best = (T, p, n)
    return best[0], best[1], db(A, B), best[2]


def between(a, b, T, t):  # same maths as the page's shader
    h, w = a.shape[:2]; f = cv2.resize(T, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32); yy, xx = np.mgrid[:h, :w].astype(np.float32); f = cv2.remap(f, xx - t * f[..., 0], yy - t * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    A = cv2.remap(a, xx - t * f[..., 0], yy - t * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); B = cv2.remap(b, xx + (1 - t) * f[..., 0], yy + (1 - t) * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (A * (1. - t) + B * t).astype(np.uint8)


def flow2(a, b, cand=None, caps=None, q=10, s=.5, info=False):
    """like flow(), but every small region takes the candidate that explains it best; cand = motion known from the scene, caps = falling drop"""
    small = [cv2.resize(i, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for i in (a, b)]; X, Y = [cv2.createCLAHE(3., (8, 8)).apply(gray(i)) for i in small]; h, w = X.shape; yy, xx = np.mgrid[:h, :w].astype(np.float32)
    def dis(init=None, fine=1, patch=8):
        d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(fine); d.setPatchSize(patch); d.setPatchStride(patch // 2); d.setVariationalRefinementIterations(8); d.setGradientDescentIterations(40)
        return d.calc(X, Y, None if init is None else init.copy())
    k = .25; Xs, Ys = [cv2.GaussianBlur(cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 2) for i in (X, Y)]
    soft = cv2.resize(cv2.calcOpticalFlowFarneback(Xs, Ys, None, .5, 5, 25, 6, 7, 1.5, cv2.OPTFLOW_FARNEBACK_GAUSSIAN), (w, h)) / k
    C = {'dis': dis(), 'dis12': dis(patch=12), 'soft': soft, 'soft+': dis(soft)}; g = camera(X, Y)
    if g is not None: C['cam'] = g; C['cam+'] = dis(g)
    for n, G in (cand or {}).items(): G = cv2.resize(G, (w, h), interpolation=cv2.INTER_LINEAR) * s; C[n] = G; C[n + '+'] = dis(G.astype(np.float32))
    A3, B3 = [cv2.GaussianBlur(i, (0, 0), .8).astype(np.float32) for i in small]; N = list(C); E = np.empty((len(N), h, w), np.float32); edge = cv2.magnitude(cv2.Sobel(gray(small[0]), cv2.CV_32F, 1, 0), cv2.Sobel(gray(small[0]), cv2.CV_32F, 0, 1))
    for i, n in enumerate(N):
        F = C[n].astype(np.float32); mx, my = xx + F[..., 0], yy + F[..., 1]; e = np.abs(cv2.remap(B3, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - A3).mean(-1); e = np.minimum(e, 60); gone = (mx < 0) | (mx > w - 1) | (my < 0) | (my > h - 1); geo = n.startswith('geo')
        e[gone] = 5. if geo and not n.endswith('+') else 11.; E[i] = cv2.blur(e, (19, 19)) * .6 + cv2.blur(e, (57, 57)) * .4 + (0. if geo else .6)
    L = E.argmin(0)
    for it in range(3):  # neighbours should agree
        V = np.stack([cv2.blur((L == i).astype(np.float32), (41, 41)) for i in range(len(N))]); L = (E - 3.5 * V).argmin(0)
    F = np.zeros((h, w, 2), np.float32)
    for i, n in enumerate(N): m = L == i; F[m] = C[n][m]
    F = np.stack([cv2.medianBlur(F[..., i], 5) for i in (0, 1)], -1); T = cv2.resize(cv2.GaussianBlur(F, (0, 0), 2.5), (a.shape[1] // q, a.shape[0] // q), interpolation=cv2.INTER_AREA) / s
    if caps and caps[0]:
        gh, gw = T.shape[:2]; cy, cx = np.mgrid[:gh, :gw].astype(np.float32); cx, cy = (cx + .5) * q, (cy + .5) * q; wl = (caps[1][0] + caps[1][1]) / 2
        for i, (p0, p1, r) in enumerate(caps[0]):
            d = p1 - p0; t = np.clip(((cx - p0[0]) * d[0] + (cy - p0[1]) * d[1]) / max(1e-3, d @ d), 0, 1); D = np.hypot(cx - p0[0] - t * d[0], cy - p0[1] - t * d[1]); m = np.clip((1.9 * r - D) / (.6 * r), 0, 1); m = m * m * (3 - 2 * m) * np.clip((wl - cy) * (1 if i == 0 else -1) / q + .5, 0, 1); T = T * (1 - m[..., None]) + m[..., None] * d.astype(np.float32)
    T = T.astype(np.float32); f = cv2.resize(T, (w // 2, h // 2), interpolation=cv2.INTER_LINEAR) * s * .5; P, Q_ = [cv2.resize(i, (w // 2, h // 2), interpolation=cv2.INTER_AREA) for i in small]; share = ' '.join(f'{n}:{(L == i).mean() * 100:.0f}' for i, n in enumerate(N) if (L == i).mean() > .02)
    return T, db(warp(P, f), Q_), db(P, Q_), share


# ---- third generation: motion centred between the frames, one-sided where something is hidden in one of them
def lift(F, k=.5):  # A->B motion given in A's pixels -> the same motion at the place where things stand half-way
    h, w = F.shape[:2]; yy, xx = np.mgrid[:h, :w].astype(np.float32); f = F
    for _ in range(2): f = cv2.remap(F, xx - k * f[..., 0], yy - k * f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return f


def flow3(a, b, G=None, q=10, s=.5, flat=False):
    """-> T (motion, px), w (0 = only A shows it, .5 = both, 1 = only B), report. Solid things move as the scene says; water chooses between
    its surface and what it mirrors; liquid that changes shape is followed in the pictures"""
    small = [cv2.resize(i, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for i in (a, b)]; X, Y = [cv2.createCLAHE(3., (8, 8)).apply(gray(i)) for i in small]; h, w = X.shape; yy, xx = np.mgrid[:h, :w].astype(np.float32)
    up = lambda z, m=cv2.INTER_LINEAR: cv2.resize(z.astype(np.float32), (w, h), interpolation=m); kind = np.full((h, w), 2, np.uint8) if G is None else up(G['kind'], cv2.INTER_NEAREST).astype(np.uint8)
    def dis(init=None, fine=1, patch=8):
        d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(fine); d.setPatchSize(patch); d.setPatchStride(patch // 2); d.setVariationalRefinementIterations(8); d.setGradientDescentIterations(40)
        return d.calc(X, Y, None if init is None else init.astype(np.float32).copy())
    C, V = {}, {}
    if G is None or (kind == 2).any() or not flat:
        k = .25; Xs, Ys = [cv2.GaussianBlur(cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 2) for i in (X, Y)]
        soft = cv2.resize(cv2.calcOpticalFlowFarneback(Xs, Ys, None, .5, 5, 25, 6, 7, 1.5, cv2.OPTFLOW_FARNEBACK_GAUSSIAN), (w, h)) / k
        C = {'dis': dis(), 'dis12': dis(patch=12), 'soft': soft, 'soft+': dis(soft)}; g = camera(X, Y)
        if g is not None: C['cam'] = g; C['cam+'] = dis(g)
        C = {n: lift(np.stack([cv2.medianBlur(F[..., i].astype(np.float32), 5) for i in (0, 1)], -1)) for n, F in C.items()}
    if G is not None:
        for i, n in ((0, 'geo'), (1, 'geom')): C[n] = up(G[f'F{i}']) * s; V[n] = (up(G[f'vA{i}']) > .5, up(G[f'vB{i}']) > .5)
        if not flat: C['geom+'] = lift(cv2.medianBlur(dis(lift(C['geom'], -.5)).astype(np.float32), 5))
    A3, B3 = [cv2.GaussianBlur(i, (0, 0), .8).astype(np.float32) for i in small]; N = list(C); E = np.empty((len(N), h, w), np.float32); IN = []
    for i, n in enumerate(N):
        F = C[n]; ax, ay, bx, by = xx - F[..., 0] / 2, yy - F[..., 1] / 2, xx + F[..., 0] / 2, yy + F[..., 1] / 2; I = lambda x, y: (x > -1) & (x < w) & (y > -1) & (y < h); iA, iB = I(ax, ay), I(bx, by); e = np.minimum(60, np.abs(cv2.remap(A3, ax, ay, 1, borderMode=cv2.BORDER_REPLICATE) - cv2.remap(B3, bx, by, 1, borderMode=cv2.BORDER_REPLICATE)).mean(-1))
        exact = n in V; e[~(iA & iB)] = 5. if exact else 13.
        if exact: vA, vB = V[n]; iA = iA & vA; iB = iB & vB; e[~(vA & vB)] = 5.
        IN.append((iA, iB)); E[i] = cv2.blur(e, (15, 15)) * .6 + cv2.blur(e, (45, 45)) * .4 + (0. if n.startswith('geo') else 1.6)
        if G is not None: E[i][kind == 0] = 0. if n == 'geo' else 99.; E[i][(kind == 1) & (n not in ('geo', 'geom'))] += 99. if flat else 2.
        if n.startswith('geom'): E[i][kind == 2] += 99.
    L = E.argmin(0)
    for it in range(4): P = np.stack([cv2.blur((L == i).astype(np.float32), (45, 45)) for i in range(len(N))]); L = (E - 6. * P).argmin(0)
    F = np.zeros((h, w, 2), np.float32); W = np.full((h, w), .5, np.float32); parts = [('geo', kind == 0)] if G is not None else []
    for z in (1, 2):  # inside water or liquid the choice changes gradually, so no seams show
        R = (kind == z).astype(np.float32)
        if not R.any(): continue
        S = cv2.GaussianBlur(R, (0, 0), 14) + 1e-4
        for i, n in enumerate(N):
            m = (L == i) & (kind == z)
            if m.any(): F += (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 14) / S * R)[..., None] * C[n]
    if G is not None: m = kind == 0; F[m] = C['geo'][m]
    for i, n in enumerate(N): m = L == i; iA, iB = IN[i]; W[m & iA & ~iB] = 0.; W[m & iB & ~iA] = 1.
    size = (a.shape[1] // q, a.shape[0] // q); F = np.stack([cv2.medianBlur(F[..., i], 5) for i in (0, 1)], -1); T = cv2.resize(cv2.GaussianBlur(F, (0, 0), .8 if G is not None else 1.6), size, interpolation=cv2.INTER_AREA) / s; W = cv2.resize(cv2.GaussianBlur(cv2.medianBlur(W, 5), (0, 0), 1.2), size, interpolation=cv2.INTER_AREA)
    if G is not None and len(G['cap']):
        gh, gw = T.shape[:2]; cy, cx = np.mgrid[:gh, :gw].astype(np.float32); cx, cy = (cx + .5) * q, (cy + .5) * q
        for i, (x0, y0, x1, y1, r) in enumerate(G['cap']):
            d = np.array([x1 - x0, y1 - y0]); t = np.clip(((cx - x0) * d[0] + (cy - y0) * d[1]) / max(1e-3, d @ d), 0, 1); D = np.hypot(cx - x0 - t * d[0], cy - y0 - t * d[1]); m = np.clip((1.9 * r - D) / (.6 * r), 0, 1); m = m * m * (3 - 2 * m) * np.clip((float(G['wl']) - cy) * (1 if i == 0 else -1) / q + .5, 0, 1); T = T * (1 - m[..., None]) + m[..., None] * d; W = W * (1 - m) + m * .5
    return T.astype(np.float32), W.astype(np.float32), ' '.join(f'{n}:{(L == i).mean() * 100:.0f}' for i, n in enumerate(N) if (L == i).mean() > .02)


def pack(T, W):
    """affine part + 8-bit rest, exactly what the page unpacks: (tile RGB, rest range in px, affine 2x3 for u,v in 0..1)"""
    gh, gw = T.shape[:2]; v, u = np.mgrid[:gh, :gw]; u, v = (u + .5) / gw, (v + .5) / gh; D = np.stack([np.ones_like(u), u, v], -1).reshape(-1, 3); K = np.ones(len(D)); X = T.reshape(-1, 2)
    for _ in range(8): M = np.linalg.lstsq(D * K[:, None], X * K[:, None], rcond=None)[0]; r = np.abs(X - D @ M).max(1); K = 1 / np.sqrt(1 + (r / 12) ** 2)
    M = np.round(M.T, 2); R = T - (D @ M.T).reshape(gh, gw, 2); m = max(4., float(np.ceil(np.abs(R).max()))); tile = np.dstack([np.clip(R / m * 127 + 128, 0, 255), np.clip(W, 0, 1) * 255]); return np.round(tile).astype(np.uint8), m, M


def unpack(tile, m, M):
    gh, gw = tile.shape[:2]; v, u = np.mgrid[:gh, :gw]; u, v = (u + .5) / gw, (v + .5) / gh; return ((tile[..., :2].astype(np.float32) - 128) / 127 * m + (np.stack([np.ones_like(u), u, v], -1) @ M.T)).astype(np.float32), tile[..., 2].astype(np.float32) / 255


SOFT = 45.
def between3(a, b, T, W, t, parts=False, near=True):  # same maths as the page's shader
    h, w = a.shape[:2]; yy, xx = np.mgrid[:h, :w].astype(np.float32); S = cv2.resize(np.dstack([T, W]).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); f = S; o = t - .5; cell = w / T.shape[1]; at = lambda i, x, y: cv2.remap(i, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for _ in range(2): mx, my = xx - o * f[..., 0], yy - o * f[..., 1]; f = at(S, mx, my)
    def look(f): c = np.clip(f[..., 2], .03, .97); A, B = at(a, xx - t * f[..., 0], yy - t * f[..., 1]).astype(np.float32), at(b, xx + (1 - t) * f[..., 0], yy + (1 - t) * f[..., 1]).astype(np.float32); return A, B, c, np.abs(A - B).max(-1) / 255 * (1 - np.abs(2 * c - 1))
    A, B, c, e = look(f)
    if near:  # where the halves disagree, the neighbouring cells are asked too; the better a candidate fits, the more it counts
        mix = lambda A, B, c: (lambda k: A * (1 - k) + B * k)((t * c / ((1 - t) * (1 - c) + t * c))[..., None]); q = np.exp(-e * SOFT)[..., None]; I = mix(A, B, c) * q; Z = q.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g = at(S, mx + dx * cell, my + dy * cell); A2, B2, c2, e2 = look(g); q = (np.exp(-(e2 + .02) * SOFT) * np.clip((e - .03) / .05, 0, 1))[..., None]; I += mix(A2, B2, c2) * q; Z += q
        I = np.clip(I / Z, 0, 255).astype(np.uint8); return (I, A, B, c) if parts else I
    k = (t * c / ((1 - t) * (1 - c) + t * c))[..., None]; I = np.clip(A * (1. - k) + B * k, 0, 255).astype(np.uint8); return (I, A, B, c) if parts else I
