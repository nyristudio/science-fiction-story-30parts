"""Layout + props of the ritual scene, shared by the cloth simulation and the render."""
from lib import *
import props
S1 = dict(size=(.62, .46, .17), seed=13, loc=(.46, -.10, .10), rot=.15)
S2 = dict(size=(.60, .34, .46), seed=5, loc=(-.06, .55, .30), rot=-.12)
S3 = dict(size=(.24, .20, .12), seed=17, loc=(-.86, -.05, .06), rot=.6)
R0, R1 = Vector((-.60, -.30, .20)), Vector((.30, .30, 1.00))      # roller: centre of small head -> centre of big head
GUA = dict(loc=(.52, .07, .465), rot=(math.radians(60), math.radians(-7), math.radians(16)))
def frame(a, b, up=Vector((0, -1, .35))):
    z = (b - a).normalized(); x = z.cross(up).normalized() * -1; y = z.cross(x); return Matrix((x, y, z)).transposed().to_4x4()
def roller_matrix(): return Matrix.Translation(R0) @ frame(R0, R1)
LEN = (R1 - R0).length
def mat_marble(name='marble', base=(.78, .69, .60), vein=(.50, .33, .17), scale=1.0, sss=.35, wet=.5):
    m, g = material(name); c = g.coord('Object', scale=(scale,) * 3); w = g.noise(c, 1.6, 5, .55, .0, out=1)
    v = g.vm('ADD', c, g.vm('MULTIPLY', w, (.7, .7, .7))); a = g.noise(v, 2.3, 9, .62); d = g.m('ABSOLUTE', g.m('SUBTRACT', a, .5)); vn = g.m('POWER', g.maprange(d, 0., .055, 1., 0.), 2.2)
    b = g.noise(v, 5.1, 6, .6); d2 = g.m('ABSOLUTE', g.m('SUBTRACT', b, .5)); vn2 = g.m('MULTIPLY', g.maprange(d2, 0., .03, 1., 0.), .28)
    col = g.mixc(g.maprange(g.noise(c, 1.1, 4), .35, .7), base, tuple(min(1, x * 1.14) for x in base)); col = g.mixc(g.m('MULTIPLY', g.m('MAXIMUM', vn, vn2), .72), col, vein)
    f = g.noise(c, 90, 4, .6)
    g.surface(principled(g, Base_Color=col, Roughness=g.maprange(f, .3, .7, .20, .32), Subsurface_Weight=sss, Subsurface_Radius=(.10, .065, .04), Subsurface_Scale=.6, Coat_Weight=wet, Coat_Roughness=.05, Normal=g.bump(f, .03, .003))); return m
def tube(name, pts, r, mat, res=10):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.resolution_u = 24; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for b, p in zip(sp.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    cu.materials.append(mat); return link(bpy.data.objects.new(name, cu))
def ellipse_prof(rx, hz, p=2.4, n=40):
    t = np.linspace(-1, 1, n); th = np.sin(t * math.pi / 2); return np.stack([rx * np.clip(1 - np.abs(th) ** p, 0, 1) ** (1 / p), hz * th], 1)
def roller(stone_mat, gold):
    """z axis runs along the handle, small head at z=0, big head at z=LEN; returns root + the two spinning heads"""
    root = link(bpy.data.objects.new('ROLLER', None)); L = LEN; P = []
    h0, h1 = .20, L - .30
    barrel = [(0, h0 + .02)] + [(.044 + .012 * math.sin(math.pi * (z - h0) / (h1 - h0)) ** .8, z) for z in np.linspace(h0 + .02, h1 - .02, 24)] + [(0, h1 - .02)]
    P.append(lathe('R_handle', barrel, 96, stone_mat))
    for z, s in ((h0, 1), (h1, -1)):
        fr = round_profile([(0, z - .045 * s), (.018, z - .045 * s), (.022, z - .012 * s), (.047, z - .008 * s), (.050, z + .030 * s), (.046, z + .034 * s), (0, z + .034 * s)], [0, .004, .012, .006, .004, .002, 0], 6); P.append(lathe('R_ferrule', fr if s > 0 else fr[::-1], 96, gold))
    heads = []
    for zc, half, rad, s in ((0., .115, .066, 1), (L, .205, .100, -1)):
        base = .165 * s if s > 0 else -.255
        arms = []
        for sx in (-1, 1):
            arms = [(0, 0, zc + base), (sx * half * .35, 0, zc + base * .80), (sx * (half + .012), 0, zc + base * .52), (sx * (half + .052), 0, zc + base * .20), (sx * (half + .040), 0, zc), (sx * (half - .015), 0, zc)]
            P.append(tube('R_arm', arms, .0125, gold))
            k = sphere('R_knob', .021, (sx * (half + .042), 0, zc), gold, 32, 16); P.append(k)
        e = lathe('R_head', ellipse_prof(rad, half, 3.0), 128, stone_mat); e.rotation_mode = 'ZYX'; e.location = (0, 0, zc); e.rotation_euler = (0, math.pi / 2, 0); P.append(e); heads.append(e)
    for o in P: o.parent = root
    root.matrix_world = roller_matrix(); return root, heads
def gua(gold):
    cu = bpy.data.curves.new('GUA', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .006; cu.bevel_depth = .020; cu.bevel_resolution = 8; cu.resolution_u = 40; cu.offset = -.020
    pts = [(-.40, -.02), (-.30, .17), (-.10, .20), (.03, .115), (.17, .20), (.33, .13), (.365, -.05), (.22, -.21), (-.02, -.235), (-.26, -.17)]
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1); sp.use_cyclic_u = True
    for b, p in zip(sp.bezier_points, pts): b.co = (*p, 0); b.handle_left_type = b.handle_right_type = 'AUTO'
    cu.materials.append(gold); o = link(bpy.data.objects.new('GUA', cu)); o.location = GUA['loc']; o.rotation_euler = GUA['rot']; return o
def pebble(name, size, seed, mat, res=360):
    pn = Perlin(seed); u = np.linspace(0, TAU, res, endpoint=False); v = np.linspace(-math.pi / 2, math.pi / 2, res // 2); U, V = np.meshgrid(u, v); s = np.array(size)
    d = np.stack([np.cos(V) * np.cos(U), np.cos(V) * np.sin(U), np.sin(V)], -1); L = (np.abs(d) ** 2.5).sum(-1, keepdims=True) ** (-1 / 2.5); P = d * L * s; m = s.mean(); n = d / s; n /= np.linalg.norm(n, axis=-1, keepdims=True)
    f = pn.fbm(P / m * .8 + seed, 3) * .085 + pn.fbm(P / m * 2.2 + 9, 2) * .016; P = P + n * (f * m * np.clip(s[2] / m, .3, 1))[..., None]; return mesh(name, P.reshape(-1, 3), grid_faces(res, res // 2, True), mat, True)
def stones(mat, res=320, floorless=False):
    out = []
    for i, S in enumerate((S1, S2, S3)):
        o = pebble(f'ST{i}', S['size'], S['seed'], mat, res); o.location = S['loc']; o.rotation_euler = (0, 0, S['rot']); out.append(o)
    return out
