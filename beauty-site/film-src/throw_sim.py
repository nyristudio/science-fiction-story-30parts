"""linen throw dropped across the bed (bed-local coordinates, z=0 is the mattress top)"""
from lib import *
reset(); s = bpy.context.scene; s.gravity = (0, 0, -9.8); NX, NY = 96, 44
o = mesh('M', [(-1, -.43, -.66), (1, -.43, -.66), (1, .43, -.66), (-1, .43, -.66), (-1, -.43, 0), (1, -.43, 0), (1, .43, 0), (-1, .43, 0)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], None, False)
b = o.modifiers.new('b', 'BEVEL'); b.width = .05; b.segments = 4; b.limit_method = 'NONE'; f = plane('F', 6, (0, 0, -.96))
for q in (o, f): bpy.context.view_layer.objects.active = q; q.modifiers.new('c', 'COLLISION'); q.collision.thickness_outer = .008; q.collision.cloth_friction = 12
u, v = np.meshgrid(np.linspace(-.82, .82, NX), np.linspace(-.33, .33, NY)); pn = Perlin(3); a = .16; x = v * math.cos(a) + u * math.sin(a) * .9; y = u * math.cos(a) - v * math.sin(a)
z = .07 + .035 * pn(np.stack([u * 2.4, v * 5, u * 0], -1)) + .02 * np.cos(v * 26 + u * 2); c = mesh('T', np.stack([x - .42, y - .12, z], -1).reshape(-1, 3), grid_faces(NX, NY), None, True)
m = c.modifiers.new('cl', 'CLOTH'); st = m.settings; st.quality = 8; st.mass = .25; st.tension_stiffness = st.compression_stiffness = 18; st.shear_stiffness = 6; st.bending_stiffness = .06; st.air_damping = 2; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .008; m.collision_settings.distance_min = .008; s.frame_end = 60
for f in range(1, 58): s.frame_set(f)
ob = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); np.savez('throw.npz', co=co, nx=NX, ny=NY); print('THROW', co.min(0), co.max(0))
