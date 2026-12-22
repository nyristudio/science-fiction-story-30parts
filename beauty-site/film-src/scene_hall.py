"""Travertine bath hall: enfilade over still water -> domed rotunda with an oculus. 1 unit = 1 m."""
from lib import *
import props
from ritual import tube, ellipse_prof
from scipy.interpolate import PchipInterpolator
N = 66; W = {}
RENDER = dict(bounces=(7, 3, 3, 6, 0), clamp_i=5.)
RC, RR_, HW = 13.4, 3.6, 3.7           # rotunda centre (y), inner radius, wall height
OC = .82                               # oculus radius
def mat_travertine(name='trav', polish=0., cyl=False, tint=(1, 1, 1), scale=1.):
    """baked vein-cut travertine (4.8 x 3.72 m tile): one colour + one height map instead of dozens of noise lookups"""
    m, g = material(name); p = g.n('NewGeometry', 0)
    if cyl:
        q = g.n('SeparateXYZ', None, None, Vector=p); yy = g.m('SUBTRACT', q.outputs[1], RC); ang = g.m('MULTIPLY', g.m('ARCTAN2', q.outputs[0], yy), 22.8 / TAU * 1.0526)
        p = g.n('CombineXYZ', 0, None, X=ang, Y=q.outputs[2], Z=0.); prj = 'FLAT'; v = g.vm('MULTIPLY', p, (1 / 4.8, 1 / 3.72, 0))
    else:
        prj = 'FLAT'; k = scale; q = g.n('SeparateXYZ', None, None, Vector=p); nz = g.n('SeparateXYZ', None, None, Vector=g.n('NewGeometry', 3)); flat = g.m('GREATER_THAN', g.m('ABSOLUTE', nz.outputs[2]), .7)
        vert = g.n('CombineXYZ', 0, None, X=g.m('ADD', q.outputs[0], q.outputs[1]), Y=q.outputs[2], Z=0.); hor = g.n('CombineXYZ', 0, None, X=q.outputs[0], Y=q.outputs[1], Z=0.)
        v = g.vm('MULTIPLY', g.n('Mix', 1, dict(data_type='VECTOR'), i0=flat, i4=vert, i5=hor), (k / 4.8, k / 3.72, 0))
    im = lambda f, cs: (lambda t: (setattr(t.image.colorspace_settings, 'name', cs), t)[1])(g.n('TexImage', None, dict(image=bpy.data.images.load(os.path.join(HERE, 'tex', f), check_existing=False), projection=prj), Vector=v))
    c = im('trav_col.png', 'sRGB').outputs[0]; h = im('trav_h.png', 'Non-Color').outputs[0]
    if tint != (1, 1, 1): c = g.mixc(1., c, tint, 'MULTIPLY')
    g.surface(principled(g, Base_Color=c, Roughness=g.maprange(h, .2, .75, .75 - polish * .3, .68 - polish * .60, 'LINEAR'), Normal=g.bump(h, .5 - polish * .32, .012))); return m
def mat_plaster():
    m, g = material('plaster'); p = g.n('NewGeometry', 0); n = g.noise(p, 1.6, 4, .6)
    g.surface(principled(g, Base_Color=g.mixc(g.maprange(n, .35, .7), (.60, .475, .355), (.72, .60, .47)), Roughness=.85)); return m
def mat_water():
    m, g = material('water'); p = g.n('NewGeometry', 0); mp = g.n('Mapping', None, None, Vector=p, Scale=(1, 1, 1)); W['wmap'] = mp
    n = g.m('ADD', g.noise(mp.outputs[0], 1.5, 3, .5, .6), g.m('MULTIPLY', g.noise(mp.outputs[0], 6.5, 3, .5, .4), .22)); b = g.bump(n, .075, .10)
    band = g.noise(g.vm('MULTIPLY', p, (.5, 3., 1.)), 1., 7, .6); col = g.mixc(g.maprange(band, .35, .65), (.022, .016, .011), (.060, .043, .030))
    # caustic net on the pool bed
    v = g.n('TexVoronoi', 0, dict(feature='SMOOTH_F1', voronoi_dimensions='3D'), Vector=g.vm('ADD', mp.outputs[0], g.vm('MULTIPLY', g.noise(mp.outputs[0], 1.6, 3, .5, out=1), (.55, .55, 0))), Scale=2.6, Smoothness=.25); ca = g.m('POWER', v, 3.2)
    col = g.mixc(g.m('MINIMUM', g.m('MULTIPLY', ca, .5), .25), col, (.30, .21, .13))
    g.surface(principled(g, Base_Color=col, Roughness=.025, IOR=1.36, Specular_IOR_Level=.62, Normal=b)); return m
def arch(cx, w, spring, z0=0., n=40):
    r = w / 2; a = np.linspace(0, math.pi, n); return [(cx + r, z0)] + [(cx + r * math.cos(t), z0 + spring + r * math.sin(t)) for t in a] + [(cx - r, z0)]
def wall(name, outer, holes, thick, mat, bevel=.018):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick / 2 - bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.offset = -bevel
    for pts in [outer] + holes:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
        for q, (x, y) in zip(sp.points, pts): q.co = (x, y, 0, 1)
    cu.materials.append(mat); o = link(bpy.data.objects.new(name, cu)); return o
def orchid(root, seed=1):
    rng = np.random.default_rng(seed); objs = []
    pm, g = material('petal'); uv = g.n('SeparateXYZ', None, None, Vector=g.n('TexCoord', 'UV')); col = g.mixc(g.maprange(uv.outputs[1], .0, .45), (.93, .80, .74), (.96, .945, .92)); p = principled(g, Base_Color=col, Roughness=.5, Subsurface_Weight=.0); t = g.n('BsdfTranslucent', None, None, Color=(.95, .90, .84)); mx = g.n('MixShader', None, None, Fac=.32); g.nt.links.new(p.outputs[0], mx.inputs[1]); g.nt.links.new(t.outputs[0], mx.inputs[2]); g.surface(mx)
    lm, g = material('lip'); g.surface(principled(g, Base_Color=(.86, .56, .20), Roughness=.45)); gm, g = material('leaf'); g.surface(principled(g, Base_Color=(.035, .075, .022), Roughness=.32, Coat_Weight=.4)); sm_, g = material('stem'); g.surface(principled(g, Base_Color=(.11, .13, .05), Roughness=.5))
    def petal(L, Wd, curl, cup, mat, nm='PET'):
        a, b = np.linspace(0, 1, 14), np.linspace(-1, 1, 11); B, A = np.meshgrid(b, a); w = Wd * np.sin(np.pi * np.clip(A * .93 + .07, 0, 1) ** .72) ** .75; x = B * w; y = A * L; z = curl * A ** 2 * L + cup * (B ** 2) * w - .05 * L * A
        return mesh(nm, np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(11, 14), mat, True, np.stack([(B + 1) / 2, A], -1).reshape(-1, 2))
    def flower(M, s):
        for ang, L, w, cr, cu in ((90, .046, .017, -.12, .2), (215, .045, .016, -.12, .2), (325, .045, .016, -.12, .2), (8, .050, .031, -.05, .25), (172, .050, .031, -.05, .25)):
            o = petal(L * s, w * s, cr, cu, pm); o.matrix_world = root @ M @ Matrix.Rotation(math.radians(ang - 90 + rng.uniform(-5, 5)), 4, 'Z') @ Matrix.Rotation(math.radians(rng.uniform(4, 14)), 4, 'X'); objs.append(o)
        o = petal(.020 * s, .009 * s, .9, .8, lm, 'LIP'); o.matrix_world = root @ M @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.radians(30), 4, 'X'); objs.append(o)
    for k, (dx, lean) in enumerate(((-1, .0), (1, .22))):
        pts = [Vector((0, 0, .0)), Vector((.02 * dx, .01, .22)), Vector((.05 * dx, .02, .42)), Vector((.17 * dx, .01, .56)), Vector((.33 * dx, -.02, .55 - .03 * k)), Vector((.44 * dx, -.04, .45))]
        st = tube('STEM', pts, .0035, sm_, 4); st.matrix_world = root; objs.append(st)
        ts = np.linspace(.50, .985, 8 - k); P = np.array([list(v) for v in pts]); tt = np.linspace(0, 1, len(P)); C = [PchipInterpolator(tt, P[:, i]) for i in range(3)]
        for j, t in enumerate(ts):
            q = Vector([float(c(t)) for c in C]) + Vector((0, -.012, -.022)); s = 1.12 - .45 * max(0, (t - .72) / .28); face = Matrix.Rotation(math.radians(90 + rng.uniform(-14, 8)), 4, 'X'); yaw = Matrix.Rotation(math.radians(rng.uniform(-26, 26) + 10 * dx), 4, 'Z'); flower(Matrix.Translation(q) @ yaw @ face, s)
    for i in range(6):
        o = petal(rng.uniform(.17, .25), rng.uniform(.026, .036), -.55, .5, gm, 'LEAF'); o.matrix_world = root @ Matrix.Rotation(i * 1.07 + rng.uniform(-.2, .2), 4, 'Z') @ Matrix.Rotation(math.radians(rng.uniform(22, 48)), 4, 'X'); objs.append(o)
    return objs
def candle(x, y, z, r, h, wax, flame, light=True):
    lathe('CANDLE', round_profile([(0, z), (r, z), (r, z + h), (r * .8, z + h - .006), (0, z + h - .010)], [0, .003, .006, .004, 0], 5), 48, wax, (x, y, 0)); t = np.linspace(0, 1, 18)
    lathe('FLAME', np.stack([.0068 * np.sin(np.pi * t ** .62) ** .9 * (1 - .15 * t), z + h + .006 + .036 * t], 1), 24, flame, (x, y, 0))
    if light: l = bpy.data.lights.new('CL', 'POINT'); l.energy = 1.1; l.color = (1., .56, .22); l.shadow_soft_size = .02; o = link(bpy.data.objects.new('CL', l)); o.location = (x, y, z + h + .05); o.visible_glossy = False
def build(orient):
    s = reset(); world((.80, .90, 1.0), .55); tr = mat_travertine('trav'); trc = mat_travertine('trav_cyl', cyl=True); pl = mat_plaster(); water = mat_water(); polished = mat_travertine('trav_pol', polish=.85, tint=(.93, .90, .86), scale=.77)
    plane('WATER', (40, 60), (0, 14, 0), mat=water)
    # enfilade: three portals, side walls with windows on the left, shallow vault
    H = 4.6; X = 2.9
    for i, y in enumerate((0., 3.3, 6.6)):
        o = wall(f'PORTAL{i}', [(-X - .4, -.2), (X + .4, -.2), (X + .4, H + .3), (-X - .4, H + .3)], [arch(0, 2.7, 2.15, -.2)], .55, tr, .02); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, y, 0)
    y0, y1 = -7., 9.2; L = y1 - y0; wins = [arch(q - y0 - L / 2, 1.25, 2.35, .55) for q in (-4.6, -1.65, 1.65, 4.95)]
    o = wall('SIDE_L', [(-L / 2, -.2), (L / 2, -.2), (L / 2, H + .3), (-L / 2, H + .3)], wins, .5, tr); o.rotation_euler = (math.pi / 2, 0, math.pi / 2); o.location = (-X - .25, (y0 + y1) / 2, 0)
    nich = [arch(q - y0 - L / 2, 1.25, 2.35, .55) for q in (-1.65, 1.65, 4.95)]; o = wall('SIDE_R', [(-L / 2, -.2), (L / 2, -.2), (L / 2, H + .3), (-L / 2, H + .3)], nich, .5, tr); o.rotation_euler = (math.pi / 2, 0, math.pi / 2); o.location = (X + .25, (y0 + y1) / 2, 0)
    plane('SIDE_R_back', (L, H + 1), (X + .52, (y0 + y1) / 2, 2), (math.pi / 2, 0, -math.pi / 2), pl); plane('CEIL', (2 * X + 1.4, L), (0, (y0 + y1) / 2, H), (math.pi, 0, 0), pl)
    # rotunda shell with openings (boolean), coffered dome
    ring = lathe('ROT', [(RR_, -.2), (RR_, HW), (RR_ + .75, HW), (RR_ + .75, -.2), (RR_, -.2)], 256, trc, (0, 0, 0)); ring.location = (0, RC, 0)
    cut = bpy.data.collections.new('CUT'); s.collection.children.link(cut)
    for a, w, sp, z0, d0, d1 in ((0, 2.5, 2.05, -.3, -.6, 1.2), (180, 2.1, 1.75, .55, -.6, .52), (62, 1.35, 2.0, .5, -.6, 1.2), (-62, 1.35, 2.0, .5, -.6, 1.2), (118, 1.35, 2.0, .5, -.6, .40), (-118, 1.35, 2.0, .5, -.6, .40)):
        cu = wall('CUTTER', arch(0, w, sp, z0), [], d1 - d0, None if False else tr, .0001); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(cu.evaluated_get(dg)); bpy.data.objects.remove(cu)
        c = bpy.data.objects.new('CUTTER', me); cut.objects.link(c); th = math.radians(a); r = RR_ + (d0 + d1) / 2; c.matrix_world = Matrix.Translation((math.sin(th) * r, RC - math.cos(th) * r, 0)) @ Matrix.Rotation(th, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'); c.hide_render = True
    b = ring.modifiers.new('b', 'BOOLEAN'); b.operand_type = 'COLLECTION'; b.collection = cut; b.solver = 'EXACT'
    nA, nB = 24 * 26, 170; th = np.arange(nA) / nA * TAU; ph1 = math.asin(OC / RR_); ph = np.linspace(math.pi / 2, ph1, nB); TH, PH = np.meshgrid(th, ph)
    fr = lambda x: x - np.floor(x); band = lambda x, e: np.clip((np.minimum(x, 1 - x) - e) / .055, 0, 1); rows = (math.pi / 2 - PH) / (math.pi / 2 - ph1) * 6.4 - .35; col = fr(TH / TAU * 24); rw = fr(rows); ok = (rows > 0) & (rows < 5)
    def sm_(x): return x * x * (3 - 2 * x)
    cof = (sm_(band(col, .13)) * sm_(band(rw, .12)) * .085 + sm_(band(col, .235)) * sm_(band(rw, .225)) * .055) * ok; R = RR_ + cof
    V = np.stack([R * np.sin(PH) * np.cos(TH), R * np.sin(PH) * np.sin(TH), R * np.cos(PH) * 1.0], -1).reshape(-1, 3); dome = mesh('DOME', V, grid_faces(nA, nB, True), pl, True); dome.location = (0, RC, HW + .16)
    dome.data.shade_smooth(); lathe('CORNICE', round_profile([(RR_ + .3, HW - .02), (RR_ - .10, HW - .02), (RR_ - .13, HW + .05), (RR_ - .05, HW + .08), (RR_ - .05, HW + .13), (RR_ + .3, HW + .17)], [0, .015, .012, .01, .01, 0], 5), 256, polished, (0, RC, 0))
    z = HW + .16 + math.cos(ph1) * RR_; lathe('OCULUS', round_profile([(OC + .10, z - .14), (OC, z - .06), (OC, z + .55), (OC + .6, z + .55)], [0, .03, .02, 0], 5), 128, polished, (0, RC, 0)); dome.modifiers.new('sol', 'SOLIDIFY').thickness = -.4
    # plinth, bed, linen, side objects
    lathe('PLINTH', round_profile([(0, .30), (1.62, .30), (1.62, .16), (1.98, .16), (1.98, -.2)], [0, .012, .004, .012, 0], 5), 200, polished, (0, RC, 0))
    bz = .30; BA = math.radians(-14)
    n0 = set(bpy.data.objects)
    _rbox('BED_foot', 1.36, .60, .20, (0, 0, bz + .10), polished, .03); _rbox('BED_top', 2.06, .90, .26, (0, 0, bz + .33), polished, .05, 5, .90)
    lin, g = material('linen'); uv = g.coord('Object', scale=(420, 420, 420)); wv = g.m('ADD', g.n('TexWave', 1, dict(bands_direction='X'), Vector=uv, Scale=.3), g.n('TexWave', 1, dict(bands_direction='Y'), Vector=uv, Scale=.3)); g.surface(principled(g, Base_Color=(.86, .81, .74), Roughness=.85, Sheen_Weight=.35, Sheen_Roughness=.5, Normal=g.bump(g.m('ADD', g.m('MULTIPLY', wv, .3), g.m('MULTIPLY', g.noise(g.coord('Object'), 5, 4, .5), 2.)), .12, .006)))
    _rbox('MATTRESS', 2.0, .86, .15, (0, 0, bz + .535), lin, .05, 6)
    tw = lathe('TOWEL', round_profile([(0, -.24), (.075, -.24), (.085, 0), (.075, .24), (0, .24)], [0, .025, .3, .025, 0], 8), 64, lin); tw.rotation_euler = (math.pi / 2, 0, 0); tw.location = (.80, 0, bz + .69)
    f = os.path.join(HERE, 'throw.npz')
    if os.path.exists(f): d = np.load(f); t = mesh('THROW', d['co'], grid_faces(int(d['nx']), int(d['ny'])), lin, True); t.location = (0, 0, bz + .61); t.modifiers.new('s', 'SUBSURF').render_levels = 1; q = t.modifiers.new('t', 'SOLIDIFY'); q.thickness = .006
    e = link(bpy.data.objects.new('BED', None))
    for o in set(bpy.data.objects) - n0 - {e}: o.parent = e
    e.location = (0, RC, 0); e.rotation_euler = (0, 0, BA)
    wax, g = material('wax'); g.surface(principled(g, Base_Color=(.90, .80, .64), Roughness=.42, Subsurface_Weight=.6, Subsurface_Radius=(.05, .025, .012), Subsurface_Scale=.7, Emission_Color=(1., .5, .18), Emission_Strength=.10)); fl = emission('flame', (1., .62, .25), 26.)
    for x, y, r, h in ((-1.36, -.52, .045, .20), (-1.24, -.68, .036, .13), (-1.47, -.36, .034, .10), (1.30, -.70, .045, .16), (1.19, -.87, .034, .24), (1.42, -.52, .036, .09)): candle(x, RC + y, bz, r, h, wax, fl)
    # back niche: warm cove glow, shelf, orchid in black vase
    blk, g = material('vase'); g.surface(principled(g, Base_Color=(.012, .010, .009), Roughness=.22, Coat_Weight=.5)); ny = RC + RR_ + .22
    for ox, oy, oz, sc, sd in ((0, ny, .55, 1., 1), (1.22, RC + .66, bz, .92, 7)):
        o = lathe('VASE', round_profile([(0, 0), (.075, 0), (.135, .10), (.12, .19), (.066, .235), (.078, .262), (.066, .262), (.055, .235), (0, .20)], [0, .01, .06, .05, .02, .004, .004, .02, 0], 8), 96, blk); o.location = (ox, oy, oz); o.scale = (sc,) * 3
        orchid(Matrix.Translation((ox, oy - .02, oz + .22 * sc)) @ Matrix.Rotation(.5 if sd == 7 else 0, 4, 'Z') @ Matrix.Scale(2.0 * sc, 4), sd)
    area('COVE', (0, RC + RR_ + .40, .62), (0, RC + RR_ + .46, 3.), 1.7, 13, (1., .62, .30), .08); area('COVE_T', (0, RC + RR_ + .12, 3.05), (0, RC + RR_ + .5, 1.2), 1.4, 9, (1., .64, .32), .10)
    for a in (118, -118): t = math.radians(a); p = Vector((math.sin(t) * (RR_ + .3), RC - math.cos(t) * (RR_ + .3), .58)); area('NCOVE', p, p + Vector((0, 0, 2)), .9, 13, (1., .60, .28), .12)
    # garden: sky card + foliage that throws dappled shade
    lf, g = material('foliage'); g.surface(principled(g, Base_Color=(.09, .13, .04), Roughness=.5)); rng = np.random.default_rng(4); n = 2600; k = 6; ang = np.linspace(0, TAU, k, endpoint=False); C = np.stack([np.zeros(n), rng.uniform(-9, 9.5, n), rng.uniform(1.2, 7.5, n)], 1); C[:, 0] = -4.6 - rng.random(n) * 4.6; dn = Perlin(8)(C * .55); C = C[dn > .02]; n = len(C)
    q = rng.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); e2 = np.cross(q, rng.normal(size=(n, 3))); e2 /= np.linalg.norm(e2, axis=1, keepdims=True); sz = rng.uniform(.09, .20, n)[:, None, None]
    V = C[:, None] + sz * (np.cos(ang)[None, :, None] * q[:, None] * 1.5 + np.sin(ang)[None, :, None] * e2[:, None] * .55); mesh('FOLIAGE', V.reshape(-1, 3), np.arange(n * k).reshape(n, k), lf, False)
    sun = bpy.data.lights.new('SUN', 'SUN'); sun.energy = 34.; sun.angle = math.radians(1.3); sun.color = (1., .76, .50); o = link(bpy.data.objects.new('SUN', sun)); o.location = (0, 0, 0); look(o, (.86, .40, -.34)); W['sun'] = o
    for q in (-4.6, -1.65, 1.65, 4.95): area('WIN', (-X - .55, q, 2.0), (2, q, 1.4), 1.2, 13, (.86, .93, 1.), 2.8)
    # oculus shaft: spot + soft cone of lit air
    zt = z + 3.2; sp = bpy.data.lights.new('SHAFT', 'SPOT'); sp.energy = 4200; sp.spot_size = math.radians(24); sp.spot_blend = .25; sp.shadow_soft_size = .16; sp.color = (1., .87, .68); o = link(bpy.data.objects.new('SHAFT', sp)); o.location = (-1.05, RC - .95, zt); look(o, (.22, RC + .10, .7)); W['spot'] = o
    cm, g = material('beam'); lw = g.n('LayerWeight', 1, None, Blend=.5); gp = g.n('SeparateXYZ', None, None, Vector=g.n('NewGeometry', 0)); core = g.m('POWER', g.m('SUBTRACT', 1., lw), 2.6); st = g.m('MULTIPLY', core, g.maprange(gp.outputs[2], .3, z, .04, .14)); st = g.m('MULTIPLY', st, g.maprange(g.noise(g.n('Mapping', 0, None, Vector=g.n('NewGeometry', 0), Scale=(1, 1, .5)), 1.4, 4, .6), .3, .7, .7, 1.2)); W['beam'] = g.n('Math', None, dict(operation='MULTIPLY'), i0=st, i1=1.)
    ad = g.n('AddShader'); g.nt.links.new(g.n('BsdfTransparent').outputs[0], ad.inputs[0]); g.nt.links.new(g.n('Emission', None, None, Color=(1., .84, .62), Strength=W['beam'].outputs[0]).outputs[0], ad.inputs[1]); g.surface(ad)
    a0, a1 = Vector((-1.05, RC - .95, zt)), Vector((.22, RC + .10, .7)); ax = (a1 - a0).normalized(); seg = 96; ang = np.arange(seg) / seg * TAU; ux = ax.cross(Vector((0, 1, 0))).normalized(); uy = ax.cross(ux); V = []
    for i in range(40):
        t = i / 39; zc = lerp(z + .1, .34, t); s_ = (zc - a0.z) / ax.z; ce = a0 + ax * s_; r = OC * s_ / ((z - a0.z) / ax.z) * .97
        V += [tuple(ce + (ux * math.cos(q) + uy * math.sin(q)) * r) for q in ang]
    o = mesh('BEAM', V, grid_faces(seg, 40, True), cm, True); o.visible_shadow = o.visible_diffuse = False
    # hidden cove behind the cornice grazes the coffers; blown-out sky above the oculus
    ce, g = material('cove'); g.surface(g.n('Emission', None, None, Color=(1., .60, .28), Strength=7.)); o = lathe('DOME_COVE', [(RR_ - .02, HW + .19), (RR_ + .10, HW + .19)], 200, ce, (0, RC, 0)); o.visible_camera = o.visible_glossy = False
    sk, g = material('sky'); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=g.coord('Object')); g.surface(g.n('Emission', None, None, Color=(1., .93, .82), Strength=g.maprange(l, .3, 3.4, 9., 3.))); o = plane('SKYCARD', 9, (0, RC, z + 3.6), mat=sk); o.visible_shadow = o.visible_diffuse = False
    # weightless haze: emission + absorption only, so it adds depth without noise
    hz, g = material('haze'); ad = g.n('AddShader'); g.nt.links.new(g.n('Emission', None, None, Color=(1., .80, .58), Strength=.0016).outputs[0], ad.inputs[0]); g.nt.links.new(g.n('VolumeAbsorption', None, None, Color=(.5, .5, .5), Density=.012).outputs[0], ad.inputs[1]); g.volume(ad)
    o = _rbox('HAZE', 9., 26., 9., (0, 5.5, 4.4), hz, 0.); o.visible_shadow = False
def _rbox(nm, sx, sy, sz, loc, mat, bev, seg=4, taper=1.):
    x, y, z = sx / 2, sy / 2, sz / 2; V = [(-x * taper, -y * taper, -z), (x * taper, -y * taper, -z), (x * taper, y * taper, -z), (-x * taper, y * taper, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    o = mesh(nm, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bev > 0); o.location = loc
    if bev > 0: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'NONE'; b.harden_normals = True
    return o
KEYS = {
 'l': [(0,  (.50, -5.4, 1.20), (-.10, 6., 1.62), 30, 9., 9.), (16, (.30, -1.2, 1.22), (-.05, 9., 1.62), 30, 9., 9.), (30, (.06, 3.6, 1.26), (0, 12., 1.62), 30, 9., 9.), (42, (-.02, 7.9, 1.30), (0, RC, 1.52), 28, 9., 6.), (50, (-.02, 9.0, 1.26), (0, RC + .3, 3.0), 24, 9., 6.), (58, (-.02, 10.4, 1.7), (0, RC + .2, 6.2), 22, 9., 6.), (65, (0, 12.4, 4.6), (0, RC, 9.4), 24, 9., 5.)],
 'p': [(0,  (.42, -5.4, 1.25), (-.08, 6., 1.95), 30, 9., 9.), (16, (.26, -1.2, 1.26), (-.04, 9., 1.95), 30, 9., 9.), (30, (.06, 3.6, 1.30), (0, 12., 1.95), 30, 9., 9.), (42, (-.02, 7.3, 1.34), (0, RC, 1.95), 28, 9., 6.), (50, (-.02, 8.6, 1.30), (0, RC + .3, 3.3), 25, 9., 6.), (58, (-.02, 10.2, 1.7), (0, RC + .2, 6.2), 24, 9., 6.), (65, (0, 12.4, 4.6), (0, RC, 9.4), 26, 9., 5.)]}
def pose(f, orient):
    W['wmap'].inputs['Location'].default_value = (.012 * f, -.020 * f, .016 * f); K = KEYS[orient]; x = [q[0] for q in K]; I = lambda get: float(PchipInterpolator(x, [get(q) for q in K])(f))
    c = [I(lambda q: q[1][i]) for i in range(3)]; t = [I(lambda q: q[2][i]) for i in range(3)]; camera(c, t, I(lambda q: q[3]), I(lambda q: q[4]), I(lambda q: q[5]), fit='AUTO')
