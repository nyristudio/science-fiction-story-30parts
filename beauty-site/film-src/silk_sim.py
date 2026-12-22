"""silk sheet falls over the set, settles, then is drawn away towards the camera; positions cached to silk.npy"""
from ritual import *
import time
t0 = time.time(); reset(); s = bpy.context.scene; s.gravity = (0, 0, -26.); s.render.fps = 48
NX = int(sys.argv[1]) if len(sys.argv) > 1 else 200; SX, SY = 3.9, 3.5; F_SET, F_END = 62, int(sys.argv[2]) if len(sys.argv) > 2 else 150
fl = plane('FLOOR', 14); col = [fl] + stones(None, 90)
def proxy(o): col.append(o); return o
rm = roller_matrix()
p = proxy(lathe('PX_h', [(0, -.02), (.07, .0), (.075, LEN * .5), (.07, LEN), (0, LEN + .02)], 24)); p.matrix_world = rm
for z, h, r in ((0, .15, .075), (LEN, .25, .108)):
    p = proxy(lathe('PX', ellipse_prof(r, h, 2.6, 16), 28)); p.matrix_world = rm @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
p = proxy(lathe('PX_g', ellipse_prof(.33, .045, 2.2, 12), 28)); p.location = GUA['loc']; p.rotation_euler = GUA['rot']
for o in col:
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .016; o.collision.thickness_inner = .08; o.collision.cloth_friction = 3.; o.collision.damping = .4
NY = int(NX * SY / SX); u = np.linspace(-SX / 2, SX / 2, NX); v = np.linspace(-SY / 2, SY / 2, NY); U, V = np.meshgrid(u, v); pn = Perlin(2)
Z = 1.17 + .05 * pn(np.stack([U * 1.1, V * 1.3, U * 0], -1)); c = mesh('SILK', np.stack([U + .02, V + .12, Z], -1).reshape(-1, 3), grid_faces(NX, NY), None, True)
g = c.vertex_groups.new(name='pin'); idx = [i for i in range(4)]; row = [i for i in range(NX)]; g.add(row, 1., 'REPLACE'); g.add([i + NX for i in range(NX)], .6, 'REPLACE')
e = link(bpy.data.objects.new('HOOK', None)); hk = c.modifiers.new('hook', 'HOOK'); hk.object = e; hk.vertex_group = 'pin'
for f, loc in [(1, (0, 0, 0)), (24, (0, .10, -1.10)), (F_SET, (0, .10, -1.10)), (F_SET + 22, (.10, -.42, -1.06)), (F_SET + 60, (.35, -2.6, -.96)), (F_END, (.50, -4.9, -1.0))]: e.location = loc; e.keyframe_insert('location', frame=f)
cl = c.modifiers.new('cloth', 'CLOTH'); st = cl.settings; st.quality = 9; st.mass = .12; st.air_damping = 1.2; st.tension_stiffness = st.compression_stiffness = 14; st.shear_stiffness = 4; st.bending_stiffness = .035; st.tension_damping = st.compression_damping = 4; st.shear_damping = 4; st.bending_damping = .4
st.vertex_group_mass = 'pin'; st.pin_stiffness = 1.; cs = cl.collision_settings; cs.collision_quality = 4; cs.distance_min = .010; cs.use_self_collision = True; cs.self_distance_min = .008; cs.self_friction = 3
cl.point_cache.frame_start = 1; cl.point_cache.frame_end = F_END; s.frame_start = 1; s.frame_end = F_END
out = []; dg = bpy.context.evaluated_depsgraph_get()
for f in range(1, F_END + 1):
    s.frame_set(f); ob = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', a)
    if f >= 40: out.append(a.reshape(-1, 3).copy())
    if f % 20 == 0 or f in (1, 2, 5, 10): print('SIM', f, f'{time.time()-t0:.0f}s zmax {a[2::3].max():.2f} zmin {a[2::3].min():.2f}', flush=True)
np.save('silk.npy', np.array(out, np.float32)); np.save('silk_dim.npy', np.array([NX, NY, 40])); print('SIM saved', np.array(out).shape, f'{time.time()-t0:.0f}s')
