import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99/tests/anim_b'); from m import *
import props_gym as G, itertools
k1={'pos':G.GYM['kids'][0],'yaw':-25}
best=[]
for k2p in [(-38.0,0.08,0.7),(-37.8,0.08,1.2),(-38.4,0.08,0.3)]:
  k2={'pos':k2p,'yaw':-30}
  for px,pz,py,tx,ty,fov in itertools.product([-36,-38,-40,-42,-44],[7,8.5,10,11.5,13],[2.4,3.2,4.0],[-40,-41,-42],[2.4,3.4],[36,42,48]):
    cam={'pos':(px,py,pz),'target':(tx,ty,1.5),'fov':fov}
    a=fp(cam,'richkid1',k1); b=fp(cam,'richkid2',k2)
    pts=[pp(cam,(-42.9,4.32,2.2)),pp(cam,(-40.3,0.1,2.5)),pp(cam,(-43.4,0,2.8))]
    ok=all(100<x<900 and 720<y<1520 for x,y in [a[:2],b[:2]]) and all(60<x<950 and 160<y<1750 for x,y in pts) and abs(a[0]-b[0])>0.55*(a[2]+b[2])
    if ok: best.append((min(a[2],b[2]),a,b,k2p,cam,pts))
best.sort(key=lambda r:-r[0])
for r in best[:6]: print(r)
