from lib import *
import props, fluid
from scipy.interpolate import PchipInterpolator
N = 81; SEG = 384; NP = 1250
F_REL, F_IMP, F_JET = 9, 17, 44                      # release, impact, end of the jet
BOT = Vector((0.0, 3.4, .2))
W = {}
def tau(f):
    if f < F_IMP: return -1 + f / F_IMP
    if f <= F_JET: return .212 * ((f - F_IMP) / (F_JET - F_IMP)) ** 1.06
    t = f - F_JET; return .212 + .0088 * t + .00036 * t * t
def mat_pool():
    m, g = material('pool'); c = g.coord('Object'); W['pool_map'] = None
    mp = g.n('Mapping', None, None, Vector=c, Scale=(1, 1, 1)); W['pool_map'] = mp
    r = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=c); far = g.maprange(r, 1.2, 7, .25, 1.)
    n = g.m('ADD', g.noise(mp.outputs[0], 1.1, 3, .5, .6), g.m('MULTIPLY', g.noise(mp.outputs[0], 5.2, 3, .5), .16))
    b = g.bump(n, g.m('MULTIPLY', far, .10), .16)
    gl = g.n('BsdfGlass', None, None, Color=(1, 1, 1), Roughness=.004, IOR=1.40, Normal=b); t = g.n('BsdfTransparent', None, None, Color=(1., .7, .35)); lp = g.n('LightPath')
    mx = g.n('MixShader', None, None, Fac=lp.outputs['Is Shadow Ray']); g.nt.links.new(gl.outputs[0], mx.inputs[1]); g.nt.links.new(t.outputs[0], mx.inputs[2]); g.surface(mx)
    g.volume(g.n('VolumeAbsorption', None, None, Color=(.95, .80, .42), Density=1.7)); return m
def mat_backdrop():
    m, g = material('backdrop'); c = g.coord('Object')
    def blob(cx, cy, sx, sy):
        v = g.n('Mapping', 0, None, Vector=c, Location=(-cx / sx, -cy / sy, 0), Scale=(1 / sx, 1 / sy, 0)); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=v); return g.m('EXPONENT', g.m('MULTIPLY', g.m('MULTIPLY', l, l), -1.))
    n = g.maprange(g.noise(g.coord('Object', scale=(.09, .2, 1)), 1., 5, .55, .5), .25, .8, .62, 1.25)
    core = g.n('Emission', None, None, Color=(1., .55, .20), Strength=g.m('MULTIPLY', blob(3.2, 1.7, 3.0, 2.5), g.m('MULTIPLY', n, 1.30)))
    wide = g.n('Emission', None, None, Color=(.95, .33, .10), Strength=g.m('MULTIPLY', blob(2.6, .8, 10, 4.2), g.m('MULTIPLY', n, .15)))
    cool = g.n('Emission', None, None, Color=(.16, .26, .34), Strength=g.m('MULTIPLY', blob(-17, 5, 12, 8), .045))
    a = g.n('AddShader'); g.nt.links.new(core.outputs[0], a.inputs[0]); g.nt.links.new(wide.outputs[0], a.inputs[1]); a2 = g.n('AddShader'); g.nt.links.new(a.outputs[0], a2.inputs[0]); g.nt.links.new(cool.outputs[0], a2.inputs[1]); g.surface(a2); return m
def build(orient):
    reset(); world((.0045, .0040, .0040), 1.0)
    W['pool'] = mesh('POOL', np.zeros((NP * SEG, 3)), grid_faces(SEG, NP, True), None, True); W['pool'].data.materials.append(mat_pool())
    W['ca'] = np.cos(np.arange(SEG) / SEG * TAU); W['sa'] = np.sin(np.arange(SEG) / SEG * TAU)
    floor, g = material('floor'); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=g.vm('MULTIPLY', g.coord('Object'), (1, 1, 0))); W['under'] = g.n('Emission', None, None, Color=(1., .74, .34), Strength=0.)
    W['under_s'] = g.n('Math', None, dict(operation='MULTIPLY'), i0=g.maprange(l, .02, .85, 1., 0.), i1=1.); g.nt.links.new(W['under_s'].outputs[0], W['under'].inputs['Strength'])
    ad = g.n('AddShader'); g.nt.links.new(W['under'].outputs[0], ad.inputs[0]); g.nt.links.new(g.n('BsdfDiffuse', None, None, Color=(.004, .004, .004)).outputs[0], ad.inputs[1]); g.surface(ad); plane('FLOOR', 160, (0, 0, -1.1), mat=floor)
    o = plane('BACKDROP', (90, 50), (0, 34, 0), (math.pi / 2, 0, 0), mat_backdrop()); o.visible_diffuse = True
    st = props.mat_wetstone('stone')
    r = props.stone('ROCK', (.98, .74, .27), 3, st); r.location = (BOT.x + .05, BOT.y + .05, -.05)
    dg = bpy.context.evaluated_depsgraph_get(); hit = r.ray_cast(Vector((0, -.05, 2)), Vector((0, 0, -1))); BOT.z = hit[1].z - .05 - .004; W['rocktop'] = BOT.z
    for i, (x, y, sx, sy, sz, sd) in enumerate([(-2.25, 5.6, .80, .62, .24, 7), (2.9, 7.4, 1.25, .9, .36, 11), (1.42, 3.55, .30, .24, .13, 5), (-1.30, 3.30, .22, .19, .10, 9), (-1.05, 4.6, .36, .3, .15, 21)]):
        q = props.stone(f'ROCK{i}', (sx, sy, sz), sd, st, 200); q.location = (x, y, -.25 * sz); q.rotation_euler = (0, 0, sd)
    props.bottle(tuple(BOT), math.radians(-6))
    cm, g = material('card'); c = g.coord('Object'); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=g.vm('MULTIPLY', c, (.85, 1.15, 0))); g.surface(g.n('Emission', None, None, Color=(1., .74, .40), Strength=g.m('MULTIPLY', g.maprange(l, .05, 1.35, 1., 0.), 2.5)))
    q = plane('CARD', (3.4, 2.6), (BOT.x, BOT.y + 1.25, BOT.z + .55), (math.pi / 2, 0, 0), cm); q.visible_camera = q.visible_glossy = q.visible_diffuse = q.visible_shadow = False
    serum = props.mat_serum('drop_serum', color=(.99, .68, .22), density=25., ior=1.40); W['serum'] = serum; W['tmp'] = []
    glass = props.mat_glass('tip_glass'); T = fluid.TIP
    tip = round_profile([(.040, T + 1.2), (.040, T + .16), (.020, T + .012), (.020, T), (.011, T), (.012, T + .02), (.028, T + .17), (.028, T + 1.2)], [0, .10, .02, .004, .004, .02, .10, 0], 10); W['tip'] = [lathe('TIP', np.vstack([tip, tip[:1]]), 96, glass)]
    ins = round_profile([(0, T + .001), (.0115, T + .001), (.0128, T + .02), (.0288, T + .17), (.0288, T + .9), (0, T + .9)], [0, .0, .02, .1, .0, 0], 10); W['tip'].append(lathe('TIP_serum', ins, 96, serum))
    # lights: big warm back light, two strips that draw the glass edges, one cool kicker, soft front fill for the label
    b = BOT; area('KEY_back', (1.5, 7.4, 4.6), (b.x, b.y, .5), 2.6, 420, (1., .74, .46), glossy=False)
    km, g = material('keyref'); l = g.n('VectorMath', 1, dict(operation='LENGTH'), i0=g.coord('Object')); v = g.maprange(l, .1, 2.3, 1., 0.); g.surface(g.n('Emission', None, None, Color=(1., .76, .48), Strength=g.m('MULTIPLY', g.m('MULTIPLY', v, v), 17.)))
    q = plane('KEYREF', 4.8, (1.5, 7.4, 4.6), mat=km); look(q, (b.x, b.y, .5)); q.visible_camera = q.visible_diffuse = q.visible_shadow = False
    area('STRIP_L', (-2.0, 3.4, 1.25), (b.x, b.y, b.z + .55), .28, 26, (1., .86, .68), 2.0); area('STRIP_R', (1.9, 2.6, 1.3), (b.x, b.y, b.z + .6), .16, 15, (1., .80, .56), 2.2)
    area('COOL', (-4.2, 1.2, 2.6), (b.x, b.y, .3), 1.4, 34, (.52, .74, 1.)); area('FILL', (.9, -1.6, 2.6), (b.x, b.y, b.z + .4), 1.3, 26, (1., .84, .66))
    area('MACRO_rim', (.9, 1.7, 1.9), (0, 0, .9), .5, 9, (1., .78, .5)); area('MACRO_l', (-1.1, .3, 1.2), (0, 0, .8), .25, 5, (.75, .87, 1.), 1.6)
#            f   cam                    target              lens  fstop focus point
KEYS = {
 'l': [(0,  (.00, -1.62, 1.350), (.000, 0, 1.352), 100, .80, (0, 0, 1.36)),
       (9,  (.02, -1.58, 1.300), (.000, 0, 1.318), 100, .80, (0, 0, 1.32)),
       (11, (.03, -1.58, 1.190), (.000, 0, 1.170), 100, .80, (0, 0, 1.17)),
       (13, (.05, -1.60, .940), (.000, 0, .870), 100, .80, (0, 0, .87)),
       (15, (.07, -1.66, .580), (.000, 0, .460), 99, .82, (0, 0, .46)),
       (17, (.10, -1.76, .260), (.000, 0, .100), 98, .85, (0, 0, .03)),
       (25, (.14, -2.10, .280), (.000, 0, .085), 95, .90, (0, 0, .05)),
       (33, (.10, -2.62, .400), (.000, 0, .165), 92, .95, (0, 0, .15)),
       (44, (-.10, -2.72, .520), (-.06, .6, .165), 82, 1.0, (0, .1, .05)),
       (56, (-.42, -2.25, .700), (-.40, 2.6, .56), 58, 1.0, (0, 2.0, .5)),
       (68, (-.66, -1.30, .800), (-.62, 3.4, .80), 48, 1.05, (0, 3.22, .8)),
       (76, (-.18, 1.85, .640), (-.05, 3.4, .60), 47, 1.05, (0, 3.22, .62)),
       (80, (.02, 3.02, .540), (.02, 3.4, .535), 46, 1.1, (0, 3.25, .55))],
 'p': [(0,  (.00, -1.75, 1.300), (.000, 0, 1.290), 100, .85, (0, 0, 1.36)),
       (9,  (.02, -1.72, 1.240), (.000, 0, 1.250), 100, .85, (0, 0, 1.32)),
       (11, (.03, -1.72, 1.130), (.000, 0, 1.100), 100, .85, (0, 0, 1.17)),
       (13, (.05, -1.76, .900), (.000, 0, .800), 100, .85, (0, 0, .87)),
       (15, (.07, -1.84, .580), (.000, 0, .400), 99, .87, (0, 0, .46)),
       (17, (.10, -1.95, .320), (.000, 0, .040), 98, .90, (0, 0, .03)),
       (25, (.14, -2.25, .340), (.000, 0, .020), 92, .95, (0, 0, .05)),
       (33, (.10, -2.70, .460), (.000, 0, .060), 84, 1.0, (0, 0, .15)),
       (44, (-.08, -2.80, .600), (.000, .6, .120), 74, 1.0, (0, .1, .05)),
       (56, (-.30, -2.30, .780), (.000, 2.6, .420), 62, 1.0, (0, 2.0, .5)),
       (68, (-.44, -1.50, .860), (.000, 3.4, .560), 60, 1.05, (0, 3.22, .8)),
       (76, (-.14, 1.55, .640), (.000, 3.4, .500), 58, 1.05, (0, 3.22, .56)),
       (80, (.01, 3.03, .490), (.010, 3.4, .480), 56, 1.1, (0, 3.25, .5))]}
def cam(f, orient):
    K = KEYS[orient]; x = [k[0] for k in K]; I = lambda get: PchipInterpolator(x, [get(k) for k in K])(f)
    c = Vector([float(I(lambda k: k[1][i])) for i in range(3)]); t = Vector([float(I(lambda k: k[2][i])) for i in range(3)]); fp = Vector([float(I(lambda k: k[5][i])) for i in range(3)])
    d = (t - c).normalized(); camera(c, t, float(I(lambda k: k[3])), float(I(lambda k: k[4])), max(.2, (fp - c).dot(d)), ratio=1.0)
def fall(f):
    """height and squash of the drop between release (9) and the moment it is gone (18)"""
    T = fluid.TIP; u = clamp((f - F_REL) / (F_IMP - F_REL)); dz = lerp(T - .095, .0, u ** 1.55); osc = .10 * math.sin(f * 2.1) * (1 - u)
    if f < F_REL + 1: k = f - F_REL; dz = T - .076 - .0717 * k ** 1.12; osc = lerp(.10, osc, k)
    if f > F_IMP: dz = -.075 * (f - F_IMP)
    return dz, osc
def pose(f, orient):
    for o in W['tmp']: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    W['tmp'] = []; t = tau(f); dz = None; T = fluid.TIP
    if f <= F_REL:
        W['tmp'].append(lathe('HANG', fluid.hanging(.30 + .70 * smooth(0, F_REL + .6, f)) + np.array([0, T]), 96, W['serum']))
    if F_REL < f < F_IMP + 1:
        dz, osc = fall(f)
        if dz > fluid.RD * 1.6:
            th = np.linspace(0, math.pi, 40); W['tmp'].append(lathe('FALL', np.stack([fluid.RD * (1 - osc / 2) * np.sin(th), dz - fluid.RD * (1 + osc) * np.cos(th)], 1), 96, W['serum'])); dz2 = None
        else: dz2 = dz
        k = smooth(F_REL, F_REL + 1, f); resid = fluid.hanging(.12) * np.array([lerp(.80, 1, k), lerp(.22, 1, k)]) + np.array([0, T]); W['tmp'].append(lathe('RESID', resid, 64, W['serum'])); dz = dz2
    prof, drops = fluid.profile(max(t, 0), dz, NP); V = np.empty((NP, SEG, 3), np.float32)
    V[..., 0] = prof[:, :1] * W['ca']; V[..., 1] = prof[:, :1] * W['sa']; V[..., 2] = prof[:, 1:]
    me = W['pool'].data; me.vertices.foreach_set('co', V.ravel()); me.update()
    for d in drops: W['tmp'].append(lathe('JDROP', d, 72, W['serum']))
    if .004 < t < .19:                                    # secondary droplets on ballistic arcs
        rng = np.random.default_rng(5)
        for i in range(5):
            a = rng.random() * TAU; v = rng.uniform(.7, 1.5); up = rng.uniform(1.5, 3.4); rr = rng.uniform(.0028, .006); z = up * (t - .004) - .5 * 98.1 * .32 * (t - .004) ** 2; r = .07 + v * (t - .004)
            if z > rr: W['tmp'].append(sphere('SPL', rr, (r * math.cos(a), r * math.sin(a), z), W['serum'], 24, 12))
    W['under_s'].inputs[1].default_value = 2.6 * smooth(10, 20, f) * (1 - smooth(44, 60, f))
    W['pool_map'].inputs['Location'].default_value = (.0, -.006 * f, .012 * f)
    for o in W['tip']: o.hide_render = f > F_IMP + 2
    cam(f, orient)
