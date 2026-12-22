from ritual import *
from scipy.interpolate import PchipInterpolator
N = 50; W = {}
RENDER = dict(bounces=(8, 3, 5, 8, 0)); CALM = int(os.environ.get('CALM', 14))
F0, F1 = 0, 34                       # silk is drawn away between these film frames
SIM0, SIM1 = 83, 132                 # matching simulation frames (the cloth is already under tension when we cut in)
def mat_silk():
    m, g = material('silk'); uv = g.n('TexCoord', 'UV'); w = g.n('Mapping', 0, None, Vector=uv, Scale=(900, 900, 1))
    wv = g.n('TexWave', 1, dict(wave_type='BANDS', bands_direction='DIAGONAL'), Vector=w, Scale=.32, Distortion=.4, Detail=1.)
    fine = g.noise(g.n('Mapping', 0, None, Vector=uv, Scale=(520, 40, 1)), 1., 3, .6)
    b = g.bump(g.m('ADD', g.m('MULTIPLY', wv, .35), g.m('MULTIPLY', fine, .8)), .10, .002)
    tg = g.n('Tangent', None, dict(direction_type='UV_MAP'))
    fr = g.n('LayerWeight', 1, None, Blend=.42)
    col = g.mixc(fr, (.83, .50, .365), (.98, .80, .66))
    p = principled(g, Base_Color=col, Roughness=.34, Metallic=.0, Specular_IOR_Level=.85, Anisotropic=.65, Tangent=tg.outputs[0], Sheen_Weight=.45, Sheen_Roughness=.35, Sheen_Tint=(1., .86, .74), Specular_Tint=(1., .82, .68), Normal=b)
    t = g.n('BsdfTranslucent', None, None, Color=(.95, .55, .36), Normal=b); mx = g.n('MixShader', None, None, Fac=.16); g.nt.links.new(p.outputs[0], mx.inputs[1]); g.nt.links.new(t.outputs[0], mx.inputs[2]); g.surface(mx); return m
def drops(target, n, seed, mat, box, rmin=.006, rmax=.02):
    """water beads sitting on a surface: ray-cast from above inside box, flattened spheres aligned to the normal"""
    rng = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; k = 0; tries = 0
    while k < n and tries < n * 12:
        tries += 1; x, y = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3]); ok, loc, nrm, _, ob, _ = sc.ray_cast(dg, Vector((x, y, 3)), Vector((0, 0, -1)))
        if not ok or ob.name not in target or nrm.z < (.3 if ob.name == 'GUA' else .55): continue
        r = rmin + (rmax - rmin) * rng.random() ** 2.6; o = sphere('BEAD', r, (0, 0, 0), mat, 28, 14); o.matrix_world = Matrix.Translation(loc - nrm * r * .28) @ nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, .62, 1)); W['beads'].append(o); k += 1
def arm_points():
    """centre lines of the gold wires that hold the two heads (denser than the cloth)"""
    out = []; L = LEN
    for zc, half, base in ((L, .205, -.255), (0., .115, .165)):
        for sx in (-1, 1):
            a = np.array([(0, 0, zc + base), (sx * half * .35, 0, zc + base * .80), (sx * (half + .012), 0, zc + base * .52), (sx * (half + .052), 0, zc + base * .20), (sx * (half + .045), 0, zc), (sx * (half + .045), 0, zc)], float)
            t = np.linspace(0, len(a) - 1, 60); out.append(np.stack([PchipInterpolator(np.arange(len(a)), a[:, i])(t) for i in range(3)], 1))
    M = np.array(roller_matrix()); q = np.vstack(out); return q @ M[:3, :3].T + M[:3, 3]
def clear_arms(co, nx):
    """the wires are thinner than the cloth resolution: calm the silk around them, then lift it over them"""
    from scipy.spatial import cKDTree
    ny = len(co) // nx; T = W.setdefault('arm', arm_points()); tree = W.setdefault('tree', cKDTree(T)); c0 = np.array([.12, .34, .62])
    if 'rim_w' not in W:
        a, b = np.mgrid[:ny, :nx]; e = np.minimum(np.minimum(a, ny - 1 - a), np.minimum(b, nx - 1 - b)); W['rim_w'] = np.clip(e / 4., 0, 1)[..., None]
    def normals(q):
        g = q.reshape(ny, nx, 3); n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)).reshape(-1, 3); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; return n * np.sign(((q - c0) * n).sum(1, keepdims=True) + 1e-9)
    def lift(q, gap, it):
        n = normals(q); q = q.copy()
        for _ in range(it):
            d, i = tree.query(q, distance_upper_bound=.18); k = np.where(np.isfinite(d))[0]
            if not len(k): break
            v = q[k] - T[i[k]]; sgn = (v * n[k]).sum(1); dt = np.linalg.norm(v - sgn[:, None] * n[k], axis=1); w = 1 - np.clip((dt - .035) / .11, 0, 1); w = w * w * (3 - 2 * w); q[k] += n[k] * (np.maximum(0, gap - sgn) * w)[:, None]
        return q
    q = lift(co, .034, 2); d, _ = tree.query(q, distance_upper_bound=.60); w = 1 - np.clip((np.where(np.isfinite(d), d, 9) - .05) / .46, 0, 1); w = (w * w * (3 - 2 * w)).reshape(ny, nx, 1) * W['rim_w']
    if w.max() <= 0: return q
    g = q.reshape(ny, nx, 3).copy()
    for _ in range(CALM):
        m = np.pad(g, ((1, 1), (1, 1), (0, 0)), 'edge'); m = (m[:-2, 1:-1] + m[2:, 1:-1] + m[1:-1, :-2] + m[1:-1, 2:]) / 4; g += (m - g) * w * .8
    return lift(g.reshape(-1, 3), .036, 3)
def build(orient):
    reset(); world((.006, .0050, .0046), 1.); gold = props.mat_gold('rgold', .13, (1., .70, .40)); W['beads'] = []
    fm, g = material('floor'); c = g.coord('Object'); v = g.vm('ADD', c, g.vm('MULTIPLY', g.noise(c, .9, 5, .6, out=1), (1.2, 1.2, 1.2))); a = g.noise(v, 1.1, 9, .62); d = g.m('ABSOLUTE', g.m('SUBTRACT', a, .5)); vn = g.m('POWER', g.maprange(d, 0., .013, 1., 0.), 2.)
    g.surface(principled(g, Base_Color=g.mixc(g.m('MULTIPLY', vn, .8), (.0095, .0080, .0072), (.30, .21, .12)), Roughness=g.maprange(g.noise(c, 18, 5), .3, .7, .05, .13), Coat_Weight=.6, Coat_Roughness=.03)); plane('FLOOR', 40, mat=fm)
    stone = mat_marble('ivory', (.60, .49, .40), (.40, .25, .13), 1.3, .0, .45); W['stones'] = stones(stone)
    quartz = mat_marble('quartz', (.86, .77, .69), (.62, .40, .20), 2.6, .45, .7); W['roller'], W['heads'] = roller(quartz, gold); W['gua'] = gua(gold)
    bpy.context.view_layer.update(); w = props.mat_glass('bead', 1.33, 0., (1, 1, 1), .97); drops(('ST0', 'ST1', 'ST2', 'GUA'), 150, 4, w, (-1.1, 1.1, -.6, .9))
    if os.environ.get('NOSILK'): np.save(os.path.join(HERE, 'fake.npy'), np.zeros((200, 16, 3), np.float32) - 5); np.save(os.path.join(HERE, 'fake_dim.npy'), np.array([4, 4, 40])); fn = 'fake'
    else: fn = 'silk'
    A = np.load(os.path.join(HERE, fn + '.npy'), mmap_mode='r'); nx, ny, f0 = np.load(os.path.join(HERE, fn + '_dim.npy')); W['A'], W['f0'], W['nx'] = A, int(f0), int(nx)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, ny / nx, ny)), -1).reshape(-1, 2); W['silk'] = mesh('SILK', A[SIM0 - f0], grid_faces(int(nx), int(ny)), mat_silk(), True, uv)
    sb = W['silk'].modifiers.new('sub', 'SUBSURF'); sb.levels = sb.render_levels = 1; so = W['silk'].modifiers.new('sol', 'SOLIDIFY'); so.thickness = .003
    cm, g = material('gcard'); c = g.coord('Object'); sp = g.n('SeparateXYZ', None, None, Vector=c); g.surface(g.n('Emission', None, None, Color=(1., .84, .66), Strength=g.m('MULTIPLY', g.m('MULTIPLY', g.maprange(sp.outputs[1], -1.2, .9, 0., 1.), g.maprange(g.m('ABSOLUTE', sp.outputs[0]), .5, 1.6, 1., 0.)), 1.7)))
    q = plane('GCARD', (3.4, 2.4), (.5, -2.3, 2.9), mat=cm); look(q, (.4, 0, .5)); q.visible_camera = q.visible_diffuse = q.visible_shadow = False
    # backdrop: rose-gold haze, low
    m, g = material('bd'); c = g.coord('Object')
    def blob(cx, cy, sx, sy):
        v = g.n('Mapping', 0, None, Vector=c, Location=(-cx / sx, -cy / sy, 0), Scale=(1 / sx, 1 / sy, 0)); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=v); return g.m('EXPONENT', g.m('MULTIPLY', g.m('MULTIPLY', l, l), -1.))
    n = g.maprange(g.noise(g.coord('Object', scale=(.14, .2, 1)), 1., 6, .6, .8), .25, .8, .45, 1.4)
    e1 = g.n('Emission', None, None, Color=(1., .50, .30), Strength=g.m('MULTIPLY', blob(3.2, 2.0, 4.2, 3.2), g.m('MULTIPLY', n, .42))); e2 = g.n('Emission', None, None, Color=(.30, .34, .42), Strength=g.m('MULTIPLY', blob(-8, 4, 6, 5), g.m('MULTIPLY', n, .035)))
    ad = g.n('AddShader'); g.nt.links.new(e1.outputs[0], ad.inputs[0]); g.nt.links.new(e2.outputs[0], ad.inputs[1]); g.surface(ad); plane('BD', (60, 34), (0, 18, 0), (math.pi / 2, 0, 0), m)
    W['key'] = area('KEY', (-2.6, 1.6, 2.9), (.1, .1, .4), 1.0, 160, (1., .78, .54), shape='DISK'); W['rim'] = area('RIM', (2.5, 2.4, 1.9), (0, .3, .5), .7, 120, (1., .64, .38), 1.8)
    area('TOP', (.2, .4, 3.8), (0, 0, .3), 1.6, 36, (1., .88, .76), shape='DISK'); area('FRONT', (1.0, -3.4, 2.0), (0, 0, .4), 1.6, 9, (.92, .90, 1.))
KEYS = {
 'l': [(0,  (.62, -1.62, .66), (-.16, -.28, .50), 50, .85, (.05, -.58, .42)),
       (10, (.44, -2.70, 1.10), (-.22, -.04, .52), 50, .90, (.05, -.30, .55)),
       (22, (.10, -3.60, 1.42), (-.40, .10, .52), 50, .95, (.05, -.05, .60)),
       (34, (.42, -4.45, 1.30), (-.58, .10, .60), 48, 1.0, (.10, -.02, .60)),
       (49, (.02, -4.00, 1.14), (-.50, .12, .63), 48, 1.0, (.16, .12, .80))],
 'p': [(0,  (.55, -1.55, .72), (-.10, -.30, .44), 55, .80, (.05, -.60, .40)),
       (10, (.42, -2.75, 1.22), (.02, -.02, .46), 53, .88, (.05, -.30, .52)),
       (22, (.22, -4.05, 1.68), (.08, .10, .38), 52, .95, (.05, -.05, .60)),
       (34, (.52, -4.40, 1.48), (.10, .10, .40), 52, 1.0, (.10, -.02, .60)),
       (49, (.22, -3.85, 1.28), (.12, .12, .50), 52, 1.0, (.16, .12, .80))]}
def pose(f, orient):
    u = clamp((f - F0) / (F1 - F0)); sf = lerp(SIM0, SIM1, u ** 1.35); A = W['A']; i = min(len(A) - 1.001, max(0, sf - W['f0'])); j = int(i); k = i - j
    co = A[j] * (1 - k) + A[j + 1] * k; co = clear_arms(np.asarray(co, np.float64), W['nx']) if not os.environ.get('NOSILK') else co; W['silk'].data.vertices.foreach_set('co', np.asarray(co, np.float32).ravel()); W['silk'].data.update(); W['silk'].hide_render = u >= 1.
    for q, h in enumerate(W['heads']): h.rotation_euler = (0, math.pi / 2, f * (.055 if q else -.08))
    W['key'].location = (-2.6 + f * .035, 1.6 - f * .012, 2.9); look(W['key'], (.1, .1, .4))
    K = KEYS[orient]; x = [q[0] for q in K]; I = lambda get: float(PchipInterpolator(x, [get(q) for q in K])(f))
    c = Vector([I(lambda q: q[1][i]) for i in range(3)]); t = Vector([I(lambda q: q[2][i]) for i in range(3)]); fp = Vector([I(lambda q: q[5][i]) for i in range(3)])
    camera(c, t, I(lambda q: q[3]), I(lambda q: q[4]), max(.2, (fp - c).dot((t - c).normalized())))
