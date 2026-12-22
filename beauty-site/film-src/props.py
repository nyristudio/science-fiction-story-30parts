from lib import *

def mat_glass(name='glass', ior=1.5, rough=0.0, tint=(1, 1, 1), shadow=.92):
    """clear glass; shadow rays pass through (tinted) so lights behind the glass still work"""
    m, g = material(name)
    b = g.n('BsdfGlass', None, None, Color=tint, Roughness=rough, IOR=ior)
    t = g.n('BsdfTransparent', None, None, Color=tuple(c * shadow for c in tint)); lp = g.n('LightPath')
    f = g.m('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    mx = g.n('MixShader', None, None, Fac=f); g.nt.links.new(b.outputs[0], mx.inputs[1]); g.nt.links.new(t.outputs[0], mx.inputs[2]); g.surface(mx); return m

def mat_serum(name='serum', color=(1., .56, .13), density=7., ior=1.40, rough=0.0, shadow_tint=(1., .62, .22)):
    m, g = material(name)
    b = g.n('BsdfRefraction', None, None, Color=(1, 1, 1), Roughness=rough, IOR=ior); gl = g.n('BsdfGlass', None, None, Color=(1, 1, 1), Roughness=rough, IOR=ior)
    t = g.n('BsdfTransparent', None, None, Color=shadow_tint); lp = g.n('LightPath')
    f = g.m('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    mx = g.n('MixShader', None, None, Fac=f); g.nt.links.new(gl.outputs[0], mx.inputs[1]); g.nt.links.new(t.outputs[0], mx.inputs[2]); g.surface(mx)
    g.volume(g.n('VolumeAbsorption', None, None, Color=color, Density=density)); return m

def mat_gold(name='gold', rough=.16, color=(1., .69, .36), brushed=0.0, scratch=.25):
    m, g = material(name); c = g.coord('Object')
    n = g.noise(c, 9, 6, .6); micro = g.noise(g.coord('Object', scale=(60, 60, 4)), 6, 3, .6)
    r = g.maprange(n, .3, .75, rough * .75, rough * 1.5)
    b = g.bump(micro, .04 * scratch, .01)
    p = principled(g, Base_Color=color, Metallic=1., Roughness=r, Normal=b, Anisotropic=brushed, Specular_Tint=(1, .93, .82)); g.surface(p); return m

def mat_rubber(name='rubber', color=(.80, .70, .58)):
    m, g = material(name); n = g.noise(g.coord('Object'), 40, 4, .5)
    g.surface(principled(g, Base_Color=color, Roughness=.42, Subsurface_Weight=.25, Subsurface_Radius=(.05, .03, .02), Subsurface_Scale=1., Normal=g.bump(n, .04, .004))); return m

def mat_label(img='tex/label.png'):
    m, g = material('label'); t = g.n('TexImage', None, dict(image=bpy.data.images.load(os.path.join(HERE, img)), extension='CLIP', interpolation='Cubic'))
    t.image.colorspace_settings.name = 'Non-Color'
    p = principled(g, Base_Color=(.020, .010, .006), Roughness=.38, Metallic=0.)
    mx = g.n('MixShader', None, None, Fac=t.outputs[0]); g.nt.links.new(g.n('BsdfTransparent').outputs[0], mx.inputs[1]); g.nt.links.new(p.outputs[0], mx.inputs[2]); g.surface(mx); return m

BR, BH = .19, .80      # bottle body radius / shoulder height (1 unit = 10 cm)
def bottle(loc=(0, 0, 0), rot=0.0, level=.60, label=True):
    """30 ml dropper bottle: thick glass, serum with meniscus, gold collar, silicone bulb, inner pipette"""
    e = link(bpy.data.objects.new('BOTTLE', None)); objs = []
    glass = mat_glass('bottle_glass', 1.5); serum = mat_serum('bottle_serum', color=(.985, .64, .18), density=7.6); gold = mat_gold('collar_gold', .14); rub = mat_rubber()
    t, base = .026, .075
    out = round_profile([(0, 0), (BR, 0), (BR, BH - .02), (.088, BH + .035), (.088, .93), (.070, .93), (.070, BH + .015), (BR - t, BH - .055), (BR - t, base), (0, base + .006)],
                        [0, .028, .085, .03, .006, .006, .03, .07, .05, 0], 10)
    # polyline is dense at fillets only -> fine for a lathe
    objs.append(lathe('B_glass', out, 192, glass))
    ri = BR - t + .003; lv = level
    men = [(0, lv)] + [(r, lv + .012 * math.exp(-(.031 + 0 if False else 0) - (ri - r) / .012)) for r in np.linspace(.034, ri, 26)]
    s = [(0, base + .003), ] + [tuple(p) for p in round_profile([(0, base + .003), (ri, base - .003), (ri, lv + .012)], [0, .05, 0], 10)[1:-1]] + [(ri, lv + .012)] + [tuple(p) for p in men[::-1][1:]]
    objs.append(lathe('B_serum', s, 160, serum))
    # pipette
    pi = round_profile([(.018, .92), (.018, .20), (.007, .135), (.013, .131), (.030, .20), (.030, .92)], [0, .05, .004, .004, .05, 0], 8)
    objs.append(lathe('B_pipette', np.vstack([pi, pi[:1]]), 64, mat_glass('pip_glass', 1.5)))
    # collar with fine grooves
    z0, z1 = .845, 1.005; prof = [(.090, z0), (.112, z0)]; prof = [tuple(p) for p in round_profile([(.091, z0), (.113, z0), (.113, z0 + .03), (.110, z0 + .034)], [0, .005, .004, 0], 6)]
    n = 0
    prof += [tuple(p) for p in round_profile([(.110, z0 + .034), (.110, z1 - .03), (.113, z1 - .026), (.113, z1), (.074, z1 + .012), (.070, z1 + .012)], [0, .002, .003, .008, .003, 0], 6)[1:]]
    objs.append(lathe('B_collar', prof, 192, gold))
    b = round_profile([(.072, 1.012), (.074, 1.03), (.068, 1.05), (.070, 1.20), (.066, 1.275), (.030, 1.305), (0, 1.307)], [0, .006, .02, .05, .03, .03, 0], 10)
    objs.append(lathe('B_bulb', b, 128, rub))
    if label:
        a = math.radians(130); nseg = 160; zc, hh = .385, .19 * a * .75 / 1.0
        th = np.linspace(-a / 2, a / 2, nseg) - math.pi / 2; zz = np.array([zc - hh / 2, zc + hh / 2]); rr = BR + .0006
        V = [(rr * math.cos(q), rr * math.sin(q), z) for z in zz for q in th]; U = [(i / (nseg - 1), j) for j in (0, 1) for i in range(nseg)]
        o = mesh('B_label', V, grid_faces(nseg, 2), mat_label(), True, U); o.visible_shadow = False; objs.append(o)
    for o in objs: o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, rot); return e

def rock(name, size=(1.0, .8, .4), power=4.2, seed=3, amp=.13, top_flat=.55, res=420, mat=None, top_z=None):
    """superellipsoid boulder with eroded facets and a calm, almost flat top"""
    pn = Perlin(seed); u = np.linspace(0, TAU, res, endpoint=False); v = np.linspace(-math.pi / 2, math.pi / 2, res // 2)
    U, V = np.meshgrid(u, v); sp = lambda w, e: np.sign(w) * np.abs(w) ** e; e = 2 / power
    d = np.stack([np.cos(V) * np.cos(U), np.cos(V) * np.sin(U), np.sin(V)], -1)
    L = (np.abs(d) ** power).sum(-1, keepdims=True) ** (-1 / power); P = d * L * np.array(size)
    q = P / max(size) * 1.6
    f = pn.fbm(q * 1.3 + 5, 4) * .6 + pn.fbm(q * 3.1, 5, ridged=True) * .28 - .12 + pn.fbm(q * 11, 4) * .07
    side = 1 - np.clip((d[..., 2] - .35) / .4, 0, 1) * top_flat * 1.55; side = np.clip(side, .06, 1)
    nrm = d / np.linalg.norm(d, axis=-1, keepdims=True); P = P + nrm * (f * side)[..., None] * amp * 2.2
    o = mesh(name, P.reshape(-1, 3), grid_faces(res, res // 2, True), mat, True); return o

def stone(name, size, seed, mat, res=360):
    """river-worn basalt: ellipsoid with slow asymmetry and faint chisel planes"""
    pn = Perlin(seed); u = np.linspace(0, TAU, res, endpoint=False); v = np.linspace(-math.pi / 2, math.pi / 2, res // 2); U, V = np.meshgrid(u, v)
    d = np.stack([np.cos(V) * np.cos(U), np.cos(V) * np.sin(U), np.sin(V)], -1); L = (np.abs(d) ** 2.5).sum(-1, keepdims=True) ** (-1 / 2.5); P = d * L
    f = pn.fbm(P * .9 + seed, 3) * .10 + pn.fbm(P * 2.6 + 9, 3) * .022 + pn.fbm(P * 9, 3) * .0035
    P = (P + d * f[..., None]) * np.array(size); return mesh(name, P.reshape(-1, 3), grid_faces(res, res // 2, True), mat, True)

def mat_wetstone(name='stone', base=(.030, .0265, .0235), wet=.34):
    m, g = material(name); c = g.coord('Object')
    n1 = g.noise(c, 2.0, 6, .55, .3); n2 = g.noise(c, 22, 8, .62); n3 = g.noise(c, 160, 4, .6)
    col = g.mixc(g.maprange(n1, .38, .74), base, (.078, .066, .055)); col = g.mixc(g.m('MULTIPLY', g.maprange(n2, .58, .74), .35), col, (.12, .10, .085))
    b = g.bump(g.m('ADD', g.m('MULTIPLY', n2, .6), g.m('MULTIPLY', n3, .4)), .30, .006)
    cb = g.bump(g.noise(c, 14, 4, .55), .07, .01, g.bump(g.noise(c, 120, 3, .5), .06, .003))
    g.surface(principled(g, Base_Color=col, Roughness=g.maprange(n2, .3, .7, .38, .6), Normal=b, Coat_Weight=g.maprange(n1, .3, .7, wet, wet * .45), Coat_Roughness=.20, Coat_IOR=1.33, Coat_Normal=cb)); return m
