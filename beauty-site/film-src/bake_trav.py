import numpy as np, cv2, time
from lib import Perlin
t0=time.time(); W,H=2016,1560; UX,VY=4.8,3.72; pn=Perlin(41); rng=np.random.default_rng(6)
u=(np.arange(W)+.5)/W*UX; v=(np.arange(H)+.5)/H*VY; U,V=np.meshgrid(u,v)
row=np.floor(V/.62).astype(int); uo=U+.8*(row%2); col=np.floor(uo/1.6).astype(int)%3; bid=row*3+col
off=rng.uniform(0,60,(18,3)); O=off[bid]; bright=rng.uniform(.88,1.07,18)[bid]
lx=(uo%1.6); ly=V%.62
def N(fx,fy,oct,gain=.5,k=0.,wx=0): 
    P=np.stack([U*fx+O[...,0]+k+wx, V*fy+O[...,1]+k, np.zeros_like(U)+O[...,2]+k],-1).astype(np.float32); return pn.fbm(P,oct,gain=gain)
warp=N(.9,.9,3,k=3)*1.3
band=N(.40,8.5,5,.58,k=1,wx=0)+0; band=pn.fbm(np.stack([U*.40+O[...,0],V*8.5+O[...,1]+warp*.62,O[...,2]],-1).astype(np.float32),5,gain=.58)
fine=pn.fbm(np.stack([U*1.3+O[...,0],V*38+O[...,1]+warp*2.8,O[...,2]+4],-1).astype(np.float32),3,gain=.55)
cloud=N(.9,.9,3,k=7); pit=pn.fbm(np.stack([U*17+O[...,0],V*52+O[...,1]+warp*3.6,O[...,2]+9],-1).astype(np.float32),3,gain=.5)
grain=pn(np.stack([U*150,V*150,U*0],-1).astype(np.float32))
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
t=sm(-.45,.50,band*.72+fine*.34); lo=np.array([.455,.335,.232]); hi=np.array([.735,.605,.465]); C=lo+(hi-lo)*t[...,None]
C=C+(np.array([.82,.71,.575])-C)*(.32*sm(.05,.75,cloud))[...,None]
pm=sm(.42,.62,pit)*sm(-.15,.35,-band+.1); C=C+(np.array([.20,.135,.09])-C)*(.66*pm)[...,None]
C*= (bright*(1+.035*grain))[...,None]
d=np.minimum(np.minimum(lx,1.6-lx),np.minimum(ly,.62-ly)); seam=1-sm(.0022,.0052,d); C=C*(1-.62*seam)[...,None]
edge=1-sm(.0,.02,d); C*=(1-.05*edge)[...,None]
h=.62+.10*fine-.52*pm-.55*seam+.03*grain
srgb=np.where(C<=.0031308,C*12.92,1.055*np.clip(C,0,1)**(1/2.4)-.055)
cv2.imwrite('tex/trav_col.png',(np.clip(srgb,0,1)[::-1,:,::-1]*255+.5).astype(np.uint8)); cv2.imwrite('tex/trav_h.png',(np.clip(h,0,1)[::-1]*255+.5).astype(np.uint8)); print('BAKED %.0fs'%(time.time()-t0))
cv2.imwrite('out/trav_prev.png',cv2.resize((np.clip(srgb,0,1)[::-1,:,::-1]*255).astype(np.uint8),(1008,780),interpolation=cv2.INTER_AREA))
