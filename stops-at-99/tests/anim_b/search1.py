import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99/tests/anim_b'); from m import *
import props_gym as G, itertools
k1={'pos':G.GYM['kids'][0],'yaw':-25}; K2=(float(sys.argv[1]),0.08,float(sys.argv[2])); k2={'pos':K2,'yaw':-10}
best=[]
for px,pz,py,tx,ty,fov in itertools.product([-31,-33,-35,-37,-39],[6,7,8.5,10,11.5],[2.4,3.2,4.0],[-41,-42,-43.5],[3.0,4.0],[36,42,48]):
    cam={'pos':(px,py,pz),'target':(tx,ty,1.5),'fov':fov}
    a=fp(cam,'richkid1',k1); b=fp(cam,'richkid2',k2)
    pts=[a[:2],b[:2],pp(cam,(-42.9,4.32,2.2)),pp(cam,(-40.5,0,3.5)),pp(cam,(-43.4,0,2.8)),pp(cam,(-40.6,0,2.8))]
    ok=all(100<x<900 and 740<y<1520 for x,y in [a[:2],b[:2]]) and all(60<x<950 and 300<y<1600 for x,y in pts[2:]) and abs(a[0]-b[0])>0.5*(a[2]+b[2])
    if ok: best.append((min(a[2],b[2]),a,b,cam,pts))
best.sort(key=lambda r:-r[0])
for r in best[:6]: print(r)
