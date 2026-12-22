"""A small private cinema seen from the seats, rendered in depth layers so the page can dolly through it:
python scene_cinema.py p|l scale spp pass[,pass...]   passes: off on row3 row2 row1 all  -> out/cinema_<o>_<pass>.exr + out/cinema_<o>.json"""
import sys, json
from lib import *
O = sys.argv[1]; SC = float(sys.argv[2]); SPP = int(sys.argv[3]); s = reset(); world((.02, .012, .006), .05); rng = np.random.default_rng(4)
PASS = (sys.argv[4] if len(sys.argv) > 4 else 'all').split(',')
SW, SH = (5.0, 5.0 / 2.39) if O == 'l' else (3.7, 2.486); SY, SZ = 7.2, 1.98 if O == 'l' else 2.05; X, H = (3.75, 3.55) if O == 'l' else (2.95, 3.62)
GRP = {}  # depth layer of every object
def tag(name):
    for o in bpy.context.scene.objects:
        if o.name not in GRP: GRP[o.name] = name

# ------------------------------------------------ materials
def leather():
    m, g = material('leather'); c = g.coord('Object'); v = g.n('TexVoronoi', 0, dict(feature='DISTANCE_TO_EDGE'), Vector=c, Scale=150.); n = g.noise(c, 9., 4); h = g.m('ADD', g.m('MULTIPLY', g.maprange(v, 0., .09), .5), g.m('MULTIPLY', n, .5))
    g.surface(principled(g, Base_Color=g.ramp(n, [(.3, (.050, .016, .010)), (.7, (.085, .028, .016))]), Roughness=g.maprange(n, .3, .7, .34, .48), Specular_IOR_Level=.55, Sheen_Weight=.25, Sheen_Roughness=.4, Sheen_Tint=(1., .62, .42), Normal=g.bump(h, .16, .004))); return m
def velvet():
    m, g = material('velvet'); c = g.coord('Object'); n = g.noise(c, 3., 5); g.surface(principled(g, Base_Color=g.ramp(n, [(.3, (.066, .0075, .0095)), (.75, (.108, .013, .0145))]), Roughness=.85, Specular_IOR_Level=.15, Sheen_Weight=.9, Sheen_Roughness=.32, Sheen_Tint=(1., .40, .34), Normal=g.bump(g.noise(c, 420., 2), .12, .001))); return m
def walnut():
    m, g = material('walnut'); c = g.coord('Object', scale=(6., 6., .7)); n = g.noise(c, 3., 6, .6, .6); g.surface(principled(g, Base_Color=g.ramp(n, [(.25, (.040, .017, .008)), (.55, (.085, .038, .017)), (.8, (.050, .021, .010))]), Roughness=.42, Specular_IOR_Level=.4)); return m
def brass():
    m, g = material('brass'); g.surface(principled(g, Base_Color=(.95, .64, .30), Metallic=1., Roughness=.24)); return m
def carpet():
    m, g = material('carpet'); c = g.coord('Object'); g.surface(principled(g, Base_Color=(.020, .009, .007), Roughness=.95, Sheen_Weight=.35, Sheen_Tint=(1., .6, .4), Normal=g.bump(g.noise(c, 260., 3), .5, .004))); return m
def matte(col, r=.9):
    m, g = material('matte'); g.surface(principled(g, Base_Color=col, Roughness=r, Specular_IOR_Level=.1)); return m
LE, VE, WA, BR, CA, DK = leather(), velvet(), walnut(), brass(), carpet(), matte((.0034, .0026, .0022))

# ------------------------------------------------ shapes
def cexp(w, e, f): v = f(w); return np.sign(v) * np.abs(v) ** e
def superq(name, cen, ax, e1, e2, mat, bend=None, nu=144, nv=72):
    def even(p, e):  # even spacing along the outline instead of clustering in the corners
        c, q = np.cos(p), np.sin(p); r = (np.abs(c) ** (2 / e) + np.abs(q) ** (2 / e)) ** (e / 2); c, q = c / r, q / r; return np.arctan2(np.sign(q) * np.abs(q) ** (1 / e), np.sign(c) * np.abs(c) ** (1 / e))
    om = even(np.linspace(-math.pi, math.pi, nu, endpoint=False), e2); et = even(np.linspace(-math.pi / 2, math.pi / 2, nv), e1); et[0], et[-1] = -math.pi / 2, math.pi / 2; E, Q = np.meshgrid(et, om, indexing='ij')
    x, y, z = ax[0] * cexp(E, e1, np.cos) * cexp(Q, e2, np.cos), ax[1] * cexp(E, e1, np.cos) * cexp(Q, e2, np.sin), ax[2] * cexp(E, e1, np.sin); V = np.stack([x, y, z], -1).reshape(-1, 3)
    if bend: V = bend(V)
    return mesh(name, V + np.array(cen), grid_faces(nu, nv, True), mat)
def tube(name, P, r, mat, seg=12):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1); sp.points.foreach_set('co', np.c_[P, np.ones(len(P))].astype(np.float32).ravel()); sp.use_cyclic_u = True; o = link(bpy.data.objects.new(name, cu)); cu.materials.append(mat); return o
def copy(o, loc):
    n = bpy.data.objects.new(o.name, o.data); n.location = loc; return link(n)
SEAT = []
def seat(cx, y, z0):
    if SEAT:
        for o in SEAT: copy(o, (cx, y, z0))
        return
    w, d, h = .52, .13, .57
    def bend(V, ch=0.):
        V = V.copy(); x, z = V[:, 0] / w, V[:, 2] / h; rear = np.clip(-V[:, 1] / d, 0, 1)
        rib = np.abs(np.sin(V[:, 0] / .0945 * math.pi + math.pi / 2)) ** .75; fade = np.clip((.93 - np.abs(x)) / .10, 0, 1) * np.clip((.90 - np.abs(z)) / .12, 0, 1); V[:, 1] -= ch * rib * fade * rear  # vertical channels, padded out
        V[:, 1] += .30 * np.abs(x) ** 2.4 * w - .16 * V[:, 2]; return V
    a = superq('back', (0, 0, .60), (w, d, h), .42, .5, LE, lambda V: bend(V, .024), 900, 160)
    th = np.linspace(0, TAU, 260, endpoint=False); P = np.stack([w * .93 * cexp(th, .42, np.cos), np.full(260, -d * .86), h * .945 * cexp(th, .42, np.sin)], -1); b = tube('pipe', bend(P) + np.array((0, 0, .60)), .0062, BR)
    SEAT.extend([a, b] + [superq('arm', (sg * .54, .42, .36), (.10, .40, .33), .35, .45, LE) for sg in (-1, 1)] + [superq('cush', (0, .46, .30), (.44, .36, .20), .4, .4, LE)])
    for o in SEAT: o.location = (cx, y, z0)
def lamp(x, y, z0):
    lathe('tab', [(0, .50), (.15, .50), (.156, .506), (.15, .515), (.03, .52), (.012, .53), (.010, .74), (0, .74)], 48, BR, (x, y, z0)); lathe('leg', [(.014, 0.), (.014, .50)], 24, BR, (x, y, z0)); lathe('foot', [(0, .0), (.12, .0), (.12, .012), (0, .02)], 48, BR, (x, y, z0))
    m, g = material('shade'); g.surface(principled(g, Base_Color=(.8, .55, .32), Roughness=.8, Emission_Color=(1., .47, .17), Emission_Strength=g.maprange(g.n('LayerWeight', 1, None, Blend=.35), 0., .8, 1.7, .30))); th = np.linspace(.25, 1., 20); lathe('shade', np.stack([.085 * np.sin(th * math.pi / 2), .74 + .085 * np.cos(th * math.pi / 2)], 1), 48, m, (x, y, z0))
    l = bpy.data.lights.new('lamp', 'POINT'); l.energy = 1.1; l.color = (1., .52, .22); l.shadow_soft_size = .03; o = link(bpy.data.objects.new('lamp', l)); o.location = (x, y, z0 + .70)

# ------------------------------------------------ room
plane('floor', (2 * X, 14), (0, 2, -.42), mat=CA)
for k, y0 in enumerate((.35, 2.05, 3.75)):  # shallow steps down to the screen
    z = -.14 * k; mesh('step', [(-X, y0 - 3 if k == 0 else y0, z), (X, y0 - 3 if k == 0 else y0, z), (X, y0 + 1.7, z), (-X, y0 + 1.7, z), (X, y0 + 1.7, z - .14), (-X, y0 + 1.7, z - .14)], [(0, 1, 2, 3), (3, 2, 4, 5)], CA, False)
    m = emission('led', (1., .55, .24), 1.5); mesh('led', [(-X, y0 + 1.702, z - .030), (X, y0 + 1.702, z - .030), (X, y0 + 1.702, z - .036), (-X, y0 + 1.702, z - .036)], [(0, 1, 2, 3)], m, False)
yy = np.linspace(-3, 7.6, 2400); prof = .022 * np.abs(np.sin(yy / .11 * math.pi)) ** .8
for sg in (-1, 1): V = np.r_[np.c_[sg * (X - prof), yy, np.full(2400, -.5)], np.c_[sg * (X - prof), yy, np.full(2400, H)]]; mesh('wall', V, grid_faces(2400, 2), WA)
plane('ceil', (2 * X, 12), (0, 2.2, H), (math.pi, 0, 0), DK); mesh('beam', [(-X, 0, 0), (X, 0, 0), (X, 0, .3), (-X, 0, .3)], [(0, 1, 2, 3)], WA, False).location = (0, SY - .7, H - .3)
STARS = np.c_[rng.uniform(-X, X, 520), rng.uniform(.2, SY - .8, 520), rng.uniform(0, 1, 520) ** 2.2]
SC_ = []
for sg in (-1, 1):
    for y in ((2.6, 5.55) if O == 'l' else (3.2, 5.9)):
        lathe('sconce', [(.0, -.11), (.045, -.11), (.05, -.10), (.05, .10), (.045, .11), (0, .11)], 40, BR, (sg * (X - .09), y, 2.15))
        for up in (-1, 1): l = bpy.data.lights.new('sc', 'SPOT'); SC_.append(l); l.energy = 60; l.color = (1., .58, .27); l.spot_size = 1.5; l.spot_blend = .9; l.shadow_soft_size = .03; o = link(bpy.data.objects.new('sc', l)); o.location = (sg * (X - .10), y, 2.15 + up * .13); look(o, (sg * (X - .06), y, 2.15 + up * 3))

# ------------------------------------------------ screen and curtains
m, g = material('screen'); c = g.n('TexCoord', 'UV'); q = g.vm('LENGTH', g.vm('MULTIPLY', g.vm('SUBTRACT', c, (.5, .5, 0)), (1., .7, 0)), out=1); g.surface(g.n('Emission', None, None, Color=g.ramp(g.maprange(q, 0., .62), [(0, (1., .80, .50)), (1, (.86, .50, .22))]), Strength=1.55)); SCREEN = m.node_tree.nodes['Emission'].inputs['Strength']; scr = plane('screen', (SW, SH), (0, SY, SZ), (math.pi / 2, 0, 0), m)
plane('frame', (SW + .5, SH + .5), (0, SY + .03, SZ), (math.pi / 2, 0, 0), DK); plane('front', (2 * X, H + 1), (0, SY + .3, H / 2 - .5), (math.pi / 2, 0, 0), DK); key = area('key', (0, SY - .06, SZ), (0, 0, SZ - .3), SW, 105, (1., .72, .42), SH)
per = Perlin(3); nx, nz = 900, 90
for sg in (-1, 1):
    x0, x1 = SW / 2 + .06, X + .05; u = np.linspace(0, 1, nx); v = np.linspace(0, 1, nz); U, Vv = np.meshgrid(u, v); w = per.fbm(np.stack([U * 9 + 5 * sg, Vv * 1.2, U * 0 + 3], -1), 3); ph = U * (x1 - x0) / .235 + .55 * per(np.stack([U * 4, Vv * .5, U * 0 + sg], -1)); amp = .085 * (1 - .25 * Vv) * (1 + .5 * w)
    y = SY - .16 - amp * (np.sin(TAU * ph) + .28 * np.sin(2 * TAU * ph + .6)) - .03 * w; x = sg * (x0 + U * (x1 - x0) + .03 * np.cos(TAU * ph)); mesh('curtain', np.stack([x, y, -.6 + Vv * (H + .5)], -1).reshape(-1, 3), grid_faces(nx, nz), VE)
for sg in (-1, 1):  # footlights washing up the folds, pin spots grazing down
    cx = sg * (SW / 2 + X) / 2; w = X - SW / 2 - .1
    area('foot', (cx, SY - .50, -.05), (cx, SY - .16, 1.7), w, 6.0, (1., .56, .30), .05); area('pin', (cx, SY - .62, H - .12), (cx, SY - .12, .6), w, 5.0, (1., .62, .34), .05)
mesh('stage', [(-X, SY - .62, -.42), (X, SY - .62, -.42), (X, SY - .62, -.12), (-X, SY - .62, -.12), (X, SY, -.12), (-X, SY, -.12)], [(0, 1, 2, 3), (3, 2, 4, 5)], WA, False)

# ------------------------------------------------ seats
rows = [(1.05, 0., (0, -1.5, 1.5)), (2.75, -.14, (-2.3, -.76, .76, 2.3)), (4.45, -.28, (0, -1.5, 1.5, -3.0, 3.0))] if O == 'l' else [(1.05, 0., (0, -1.5, 1.5)), (2.75, -.14, (-.70, .70)), (4.45, -.28, (0, -1.42, 1.42))]
tag('wall')
for k, (y, z, xs) in enumerate(rows):
    for x in xs: seat(x, y, z)
    if k == 0:
        for x in (-.75, .75): lamp(x, y + .30, z)
    if k == 1: lamp(0., y + .25, z)
    tag(f'row{k + 1}')

# ------------------------------------------------ house lights (only for the "on" pass) and a breath of projector spill
house = [area('cove', (sg * (X - .25), 3.4, H - .10), (sg * (X - .9), 3.4, H), 7., 190, (1., .66, .38), .10) for sg in (-1, 1)] + [area('down', (x, y, H - .05), (x, y, 0), .5, 62, (1., .70, .44)) for x in (-1.6, 1.6) for y in (1.2, 3.2, 5.2)]
area('spill', (0, -2.6, 3.0), (0, 3, .6), 1.2, 26, (1., .62, .36)); tag('light')

# ------------------------------------------------ camera: perfectly level, framed with lens shift, so the screen stays a true rectangle
CY, CZ = -1.05, 1.42; D = SY - CY; vw = 10.33 if O == 'l' else SW / .82; hz = .497 if O == 'l' else .405  # view width at the screen (m), horizon (0 = top)
cam = camera((0, CY, CZ), (0, SY, CZ), 36 * D / vw if O == 'l' else 36 * D / (vw * 16 / 9), 5.6, D)
setup('l', 1, SPP, (7, 4, 4, 2, 0), 4., False, .012); sc = bpy.context.scene; r = sc.render; w, h = (1920, 1080) if O == 'l' else (1080, 1920); r.resolution_x, r.resolution_y = int(w * SC / 2) * 2, int(h * SC / 2) * 2
cam.data.shift_y = (hz - .5) * h / max(w, h); r.image_settings.color_mode = 'RGBA'; r.film_transparent = True; bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view as W2C
P2 = lambda x, y, z: (lambda q: (q.x, 1 - q.y))(W2C(sc, cam, Vector((x, y, z))))
a, b = P2(-SW / 2, SY, SZ + SH / 2), P2(SW / 2, SY, SZ - SH / 2)
stars = [[*P2(x, y, H - .004), 1 / (y - CY), q] for x, y, q in STARS]
json.dump(dict(stars=stars, size=[w, h], hole=[a[0], a[1], b[0] - a[0], b[1] - a[1]], vp=P2(0, SY, CZ), focal=D / vw, depth=dict(wall=D, **{f'row{k + 1}': q[0] - CY for k, q in enumerate(rows)})), open(os.path.join(HERE, f'out/cinema_{O}.json'), 'w'), indent=1)
print('RECT', [round(v, 4) for v in (*a, *b)], 'VP', [round(v, 4) for v in P2(0, SY, CZ)], flush=True)
for p in (['off', 'on', 'row3', 'row2', 'row1'] if PASS == ['all'] else PASS):
    layer = 'wall' if p in ('off', 'on') else p
    for o in sc.objects:
        g = GRP.get(o.name)
        if o.type == 'LIGHT': continue
        o.visible_camera = True; o.is_holdout = layer != 'wall' and g != layer
        if g and g.startswith('row') and g != layer: o.visible_camera = False
    on = p == 'on'; SCREEN.default_value = .04 if on else 1.55; key.data.energy = 8 if on else 105
    for l in house: l.hide_render = not on
    for l in SC_: l.energy = 110 if on else 34
    print(f'CINEMA {O} {p} {render(os.path.join(HERE, f"out/cinema_{O}_{p}.exr")):.1f}s', flush=True)
