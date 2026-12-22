"""Shared helpers for the Maison Lumiere film (Blender 5.3 as a module, Cycles CPU)."""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = math.tau

def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def smooth(a, b, v):
    t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new('World')
    return s

# ---------------------------------------------------------------- node DSL
class G:
    def __init__(self, nt): self.nt = nt
    def n(self, typ, out=None, props=None, **kw):
        n = self.nt.nodes.new('ShaderNode' + typ)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in kw.items():
            if k[0] == 'i' and k[1:].isdigit(): sock = n.inputs[int(k[1:])]
            else: sock = n.inputs[k.replace('_', ' ')]
            self.put(sock, v)
        return n if out is None else n.outputs[out]
    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): self.nt.links.new(v.outputs[0], sock)
        else:
            if hasattr(sock.default_value, '__len__') and not hasattr(v, '__len__'): v = [v] * len(sock.default_value)
            if hasattr(v, '__len__') and hasattr(sock.default_value, '__len__') and len(v) == 3 and len(sock.default_value) == 4: v = (*v, 1)
            sock.default_value = v
    def m(self, op, a, b=0.0, c=None, clampit=False):
        kw = dict(i0=a, i1=b)
        if c is not None: kw['i2'] = c
        return self.n('Math', 0, dict(operation=op, use_clamp=clampit), **kw)
    def vm(self, op, a, b=(0, 0, 0), out=0): return self.n('VectorMath', out, dict(operation=op), i0=a, i1=b)
    def mixc(self, f, a, b, blend='MIX'):
        return self.n('Mix', 2, dict(data_type='RGBA', blend_type=blend), i0=f, i6=a, i7=b)
    def ramp(self, f, stops, interp='LINEAR'):
        n = self.n('ValToRGB', None, None, Fac=f); r = n.color_ramp; r.interpolation = interp
        while len(r.elements) < len(stops): r.elements.new(0.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p; e.color = (c, c, c, 1) if not hasattr(c, '__len__') else (*c[:3], 1)
        return n.outputs[0]
    def maprange(self, v, a, b, c=0.0, d=1.0, kind='SMOOTHSTEP'):
        return self.n('MapRange', 0, dict(interpolation_type=kind), i0=v, i1=a, i2=b, i3=c, i4=d)
    def coord(self, out='Object', scale=None, rot=None, loc=None):
        c = self.n('TexCoord', out)
        if scale is None and rot is None and loc is None: return c
        return self.n('Mapping', 0, None, Vector=c, Scale=scale or (1, 1, 1), Rotation=rot or (0, 0, 0), Location=loc or (0, 0, 0))
    def noise(self, vec, scale, detail=4, rough=.5, dist=0., out=0, **kw):
        return self.n('TexNoise', out, None, Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist, **kw)
    def bump(self, h, strength=.2, dist=.02, normal=None):
        kw = dict(Height=h, Strength=strength, Distance=dist)
        if normal is not None: kw['Normal'] = normal
        return self.n('Bump', 0, None, **kw)

def material(name):
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    g = G(nt); out = nt.nodes.new('ShaderNodeOutputMaterial'); g.out = out; g.mat = m
    def surf(s): g.put_link(s, out.inputs['Surface'])
    g.put_link = lambda s, i: nt.links.new(s.outputs[0] if isinstance(s, bpy.types.Node) else s, i)
    g.surface = lambda s: g.put_link(s, out.inputs['Surface'])
    g.volume = lambda s: g.put_link(s, out.inputs['Volume'])
    return m, g

def principled(g, **kw): return g.n('BsdfPrincipled', None, None, **kw)

def emission(name, color, strength):
    m, g = material(name); g.surface(g.n('Emission', None, None, Color=color, Strength=strength)); return m

def world(color=(0, 0, 0), strength=0.0, hdri=None, rot=0.0):
    w = bpy.context.scene.world; nt = w.node_tree; nt.nodes.clear(); g = G(nt)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    if hdri:
        img = bpy.data.images.load(hdri); c = g.coord('Generated', rot=(0, 0, rot))
        t = g.n('TexEnvironment', 0, dict(image=img), Vector=c); bg = g.n('Background', None, None, Color=t, Strength=strength)
    else: bg = g.n('Background', None, None, Color=color, Strength=strength)
    nt.links.new(bg.outputs[0], out.inputs[0]); return g, out

# ---------------------------------------------------------------- meshes
def link(o, col=None): (col or bpy.context.scene.collection).objects.link(o); return o

def mesh(name, verts, faces, mat=None, smooth=True, uv=None):
    me = bpy.data.meshes.new(name)
    v = np.asarray(verts, np.float32); f = np.asarray(faces, np.int32) if not isinstance(faces, list) or (faces and len({len(q) for q in faces}) == 1) else faces
    if isinstance(f, np.ndarray) and f.ndim == 2:
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        n, k = f.shape; me.loops.add(n * k); me.polygons.add(n)
        me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32))
        if uv is not None:
            l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[f.ravel()].ravel())
        me.update(calc_edges=True)
    else: me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in faces])
    me.validate(); 
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(o)

def grid_faces(nu, nv, wrap_u=False):
    """faces of an (nv rows) x (nu cols) vertex grid"""
    c = np.arange(nu if wrap_u else nu - 1); r = np.arange(nv - 1)
    C, R = np.meshgrid(c, r); C2 = (C + 1) % nu
    return np.stack([R * nu + C, R * nu + C2, (R + 1) * nu + C2, (R + 1) * nu + C], -1).reshape(-1, 4)

def support(prof, e=.0016, big=.012):
    """add holding points beside corners so smooth shading never bends a straight wall (critical for refraction)"""
    P = [np.array(p, float) for p in prof]; out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        if L > big: u = (b - a) / L; out += [a + u * e, a + u * e * 3, b - u * e * 3, b - u * e]
        out.append(b)
    return np.array(out)

def lathe(name, prof, seg=128, mat=None, center=(0, 0, 0), smooth=True):
    """revolve (r,z) profile around z. Points with r==0 are fine (degenerate quads are validated away)."""
    p = support(prof) if len(prof) < 400 else np.asarray(prof, np.float64); a = np.arange(seg) / seg * TAU
    x = np.outer(p[:, 0], np.cos(a)); y = np.outer(p[:, 0], np.sin(a)); z = np.repeat(p[:, 1:2], seg, 1)
    v = np.stack([x + center[0], y + center[1], z + center[2]], -1).reshape(-1, 3)
    u = np.stack([np.tile(np.arange(seg) / seg, (len(p), 1)), np.repeat(np.linspace(0, 1, len(p))[:, None], seg, 1)], -1).reshape(-1, 2)
    o = mesh(name, v, grid_faces(seg, len(p), True), mat, smooth, u)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); 
    if smooth: o.data.shade_smooth()
    return o

def round_profile(pts, radii, n=8):
    """polyline (r,z) with per-corner fillet radius -> dense smooth profile"""
    P = [np.array(p, float) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; r = radii[i]
        if r <= 0: out.append(b); continue
        u = (a - b) / np.linalg.norm(a - b); w = (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(u @ w, -1, 1)); d = min(r / math.tan(ang / 2), np.linalg.norm(a - b) * .499, np.linalg.norm(c - b) * .499); r2 = d * math.tan(ang / 2)
        bis = (u + w) / np.linalg.norm(u + w); cen = b + bis * (r2 / math.sin(ang / 2))
        s = b + u * d; e = b + w * d; a0 = s - cen; a1 = e - cen
        th = math.acos(np.clip(a0 @ a1 / (np.linalg.norm(a0) * np.linalg.norm(a1)), -1, 1))
        for k in range(n + 1):
            t = k / n; q = (math.sin((1 - t) * th) * a0 + math.sin(t * th) * a1) / math.sin(th) if th > 1e-5 else a0
            out.append(cen + q)
    out.append(P[-1]); return np.array(out)

def plane(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    sx, sy = size if hasattr(size, '__len__') else (size, size)
    o = mesh(name, [(-sx/2, -sy/2, 0), (sx/2, -sy/2, 0), (sx/2, sy/2, 0), (-sx/2, sy/2, 0)], [(0, 1, 2, 3)], mat, False, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.location = loc; o.rotation_euler = rot; return o

def sphere(name, r, loc, mat=None, seg=48, rings=24):
    th = np.linspace(0, math.pi, rings + 1); return lathe(name, np.stack([r * np.sin(th), -r * np.cos(th)], 1), seg, mat, loc)

def look(o, target, roll=0.0):
    d = Vector(target) - Vector(o.location); q = d.to_track_quat('-Z', 'Y'); o.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler()

def camera(loc, target, lens=50, fstop=None, focus=None, ratio=1.0, sensor=36, fit='AUTO', roll=0.0):
    s = bpy.context.scene; c = s.camera
    if c is None: c = link(bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM'))); s.camera = c
    c.location = loc; look(c, target, roll); d = c.data; d.lens = lens; d.sensor_width = sensor; d.sensor_height = sensor; d.sensor_fit = fit; d.clip_start = .002; d.clip_end = 500
    if fstop:
        d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.aperture_ratio = ratio
        d.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    else: d.dof.use_dof = False
    return c

def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spread=math.pi, camera_vis=False, glossy=True, shape=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color[:3]; l.size = size; l.spread = spread
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    if shape: l.shape = shape
    o = link(bpy.data.objects.new(name, l)); o.location = loc; look(o, target); o.visible_camera = camera_vis; o.visible_glossy = glossy; return o

# ---------------------------------------------------------------- vectorised gradient noise
class Perlin:
    def __init__(self, seed=0):
        r = np.random.default_rng(seed); self.p = np.tile(r.permutation(256), 3)
        g = r.normal(size=(256, 3)); self.g = g / np.linalg.norm(g, axis=1, keepdims=True)
    def __call__(self, P):
        P = np.asarray(P, float); i = np.floor(P).astype(int); f = P - i; i &= 255; w = f * f * f * (f * (f * 6 - 15) + 10); res = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    h = self.p[self.p[self.p[i[..., 0] + dx] + i[..., 1] + dy] + i[..., 2] + dz]
                    d = (self.g[h] * (f - np.array([dx, dy, dz]))).sum(-1)
                    res = res + d * (w[..., 0] if dx else 1 - w[..., 0]) * (w[..., 1] if dy else 1 - w[..., 1]) * (w[..., 2] if dz else 1 - w[..., 2])
        return res * 1.6
    def fbm(self, P, oct=5, lac=2.03, gain=.5, ridged=False):
        a, s, t = 1., 0., np.asarray(P, float)
        for o in range(oct):
            n = self(t + 17.3 * o); s = s + a * ((1 - 2 * np.abs(n)) if ridged else n); a *= gain; t = t * lac
        return s

# ---------------------------------------------------------------- render
RES = {'p': (720, 1280), 'l': (1440, 602)}
def setup(orient='l', scale=1.0, spp=48, bounces=(12, 3, 6, 12, 1), clamp_i=8.0, guide=False, thr=.03, seed=1):
    s = bpy.context.scene; r = s.render; c = s.cycles
    r.engine = 'CYCLES'; c.device = 'CPU'; r.threads_mode = 'AUTO'
    w, h = RES[orient]; r.resolution_x = int(round(w * scale / 2) * 2); r.resolution_y = int(round(h * scale / 2) * 2); r.resolution_percentage = 100
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = max(12, spp // 4)
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = bounces; c.transparent_max_bounces = 24
    c.sample_clamp_indirect = clamp_i; c.sample_clamp_direct = 0; c.blur_glossy = .6; c.caustics_reflective = True; c.caustics_refractive = True
    c.use_guiding = guide; c.use_light_tree = True; c.seed = seed; c.use_animated_seed = False
    r.use_persistent_data = True; r.film_transparent = False; r.filter_size = 1.2
    i = r.image_settings; i.media_type = 'IMAGE'; i.file_format = 'OPEN_EXR'; i.color_mode = 'RGB'; i.color_depth = '16'; i.exr_codec = 'DWAA'
    return s

def render(path):
    s = bpy.context.scene; s.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t
