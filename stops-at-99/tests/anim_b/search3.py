import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99/tests/anim_b'); from m import *
import props_gym as G, itertools
SLOT=(-42.9,4.32,2.2)
res=[]
for k2p in [(-38.2,0.08,0.4),(-37.9,0.08,1.0),(-38.6,0.08,-0.2)]:
  for x,z,y,tx,ty,fov in itertools.product([-46,-44,-42,-40],[9,11,13,15],[3.0,3.8,4.6],[-41.5,-40.5,-39.5],[2.4,3.2],[40,46,52]):
    cam={'pos':(x,y,z),'target':(tx,ty,1.5),'fov':fov}
    y1=yaw_to=None
    import math
    k1={'pos':G.GYM['kids'][0],'yaw':math.degrees(math.atan2(x+39.7,z-1.9))*0.6}
    k2={'pos':k2p,'yaw':math.degrees(math.atan2(x-k2p[0],z-k2p[2]))*0.6}
    a=fp(cam,'richkid1',k1); b=fp(cam,'richkid2',k2); s=pp(cam,SLOT); bo=pp(cam,(-40.75,0.26,2.15))
    if all(110<q[0]<900 and 790<q[1]<1300 for q in (a,b)) and 120<s[0]<a[0]-a[2]*0.7 and s[1]>710 and b[0]>a[0]+0.6*(a[2]+b[2])/2 and bo[1]<1600:
      res.append((min(a[2],b[2]),(x,y,z),(tx,ty),fov,k2p,a,b,s,bo))
res.sort(key=lambda r:-r[0]); [print(r) for r in res[:8]]
