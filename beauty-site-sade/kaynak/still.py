# still.py <hero|heroP|gua|spa> <scale> <spp>   quiet daylight still lifes
import sys; import os; B=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../beauty-site/film-src')); sys.path.insert(0,B)
from lib import *; import props, ritual
k,sc,spp=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); s=reset(); setup('l',1,spp,(14,4,8,14,1),8,thr=.015)
r=s.render; r.resolution_x,r.resolution_y={'hero':(1800,1120),'heroP':(1000,1250),'gua':(1120,1400),'spa':(1120,1400),'heroC':(1120,1400)}[k]; r.resolution_percentage=int(sc*100)
def plaster(col=(.72,.545,.475)):
    m,g=material('plaster'); c=g.coord('Object'); n=g.noise(c,1.3,5,.6); f=g.noise(c,45,6,.65)
    g.surface(principled(g,Base_Color=g.mixc(g.maprange(n,.3,.7),tuple(x*.965 for x in col),col),Roughness=.82,Specular_IOR_Level=.25,Normal=g.bump(f,.10,.004))); return m
pl=plaster(); marble=ritual.mat_marble('m',base=(.86,.80,.75),vein=(.60,.46,.38),wet=.12,sss=.25); gold=props.mat_gold('g',.2,scratch=.12)
def sun(az,el,power,size=.9):
    d=Vector((math.cos(math.radians(az))*math.cos(math.radians(el)),math.sin(math.radians(az))*math.cos(math.radians(el)),math.sin(math.radians(el))))
    l=bpy.data.lights.new('sun','SUN'); l.energy=power; l.angle=math.radians(size); l.color=(1,.90,.80); o=link(bpy.data.objects.new('sun',l)); look(o,-d); return d
def disc(r_,h,loc,mat,bev=.012):
    return lathe('plinth',round_profile([(0,0),(r_,0),(r_,h),(0,h)],[0,bev,bev,0],8),256,mat,loc)
def bars(d,cen,off,w,gap,n,rot):  # window bars between sun and scene
    m,g=material('bar'); g.surface(principled(g,Base_Color=(.02,.02,.02)))
    x=Vector((0,0,1)).cross(d).normalized(); y=d.cross(x)
    for i in range(n):
        u=x*math.cos(rot)+y*math.sin(rot); v=y*math.cos(rot)-x*math.sin(rot); c=Vector(cen)+d*3+v*(off+i*gap); P=[c+u*a*6+v*b*w/2 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        o=mesh('bar',[tuple(p) for p in P],[(0,1,2,3)],m,False); o.visible_camera=False; o.visible_glossy=False
if k.startswith('hero'):
    # floor sweeping up into the wall
    p=[(-6,0),(1.6,0)]+[(1.6+.9*math.sin(a),.9-.9*math.cos(a)) for a in np.linspace(0,math.pi/2,40)[1:]]+[(2.5,6)]
    V=[(x,y,z) for y,z in p for x in(-9,9)]; mesh('sweep',V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(p)-1)],pl)
    disc(.52,.26,(0,0,0),pl); disc(.30,.13,(-.62,-.34,0),pl)
    props.bottle((0,0,.262),math.radians(-8),.62); st=ritual.pebble('s',(.17,.13,.085),13,marble,260); st.location=(-.60,-.34,.20); st.rotation_euler=(0,0,.5)
    d=sun(205,33,4.2,.7); bars(d,(0,0,.6),-1.75,.9,3.05,2,math.radians(8))
    area('sky',(-3,-3.5,4),(0,0,.5),4,55,(.86,.92,1)); area('card',(2.2,-1.6,1.3),(0,0,.6),1.2,7,(1,.95,.9))
    if k=='hero': camera((.0,-6.2,1.35),(-.72,0,.74),62,5.6,6.2,fit='HORIZONTAL')
    elif k=='heroC': camera((-1.9,-4.6,2.3),(.02,0,.84),134,5.6,5.2,fit='HORIZONTAL')
    else: camera((.0,-6.2,1.35),(-.10,0,.80),112,5.6,6.2,fit='HORIZONTAL')
else:
    plane('floor',12,mat=pl); d=sun(150,36,4.2,.7); area('sky',(2.5,-2,4),(0,0,0),4,60,(.86,.92,1))
    if k=='gua':
        ro,_=ritual.roller(marble,gold); ro.matrix_world=Matrix.Translation((-.62,.42,.105))@Matrix.Rotation(math.radians(-62),4,'Z')@Matrix.Rotation(math.radians(90),4,'Y')@Matrix.Rotation(math.radians(90),4,'Z')
        g=ritual.gua(marble); g.location=(.40,.22,.028); g.rotation_euler=(0,0,math.radians(58))
        bars(d,(0,0,0),1.0,.8,3,1,math.radians(-4)); camera((-.02,-1.25,5),(-.02,-.10,0),98,8,fit='HORIZONTAL')
    else:
        disc(.60,.10,(0,-.02,0),pl)
        for sz,sd,lo,ro in(((.36,.29,.115),13,(-.03,-.05,.205),.3),((.255,.215,.095),5,(.0,-.03,.395),1.2),((.15,.13,.07),17,(-.02,-.04,.545),2.0)):
            o=ritual.pebble('p',sz,sd,marble,300); o.location=lo; o.rotation_euler=(0,0,ro)
        for sz,sd,lo in(((.16,.13,.075),29,(.60,-.52,.07)),((.10,.085,.05),31,(.42,-.68,.045))): o=ritual.pebble('p',sz,sd,marble,240); o.location=lo
        bars(d,(0,0,.2),1.25,.8,3,1,math.radians(-4)); camera((.1,-3.7,3.5),(.08,-.12,.20),102,8,fit='HORIZONTAL')
world((.80,.87,1.),.42); v=s.view_settings; v.view_transform='AgX'; v.look='AgX - Medium High Contrast'; v.exposure=.38
i=r.image_settings; i.file_format='PNG'; i.color_depth='8'; print(k,render(f'{__file__.rsplit("/",1)[0]}/{k}.png'))
