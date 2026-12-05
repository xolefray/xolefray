import sys, math; sys.path.insert(0,'/home/user/xolefray/stops-at-99/tests/anim_b'); from m import *
import props_gym as G, itertools
SLOT=(-42.9,4.32,2.2)
res=[]
for k2p in [(-46.6,0.08,2.45)]:
  for x,z,y,tx,ty,fov in itertools.product([-38,-36,-34,-32,-30],[7,9,11,13,15],[3.0,3.8,4.6],[-44,-43,-42],[2.4,3.2],[40,46,52]):
    cam={'pos':(x,y,z),'target':(tx,ty,1.5),'fov':fov}
    k1={'pos':G.GYM['kids'][0],'yaw':20}
    k2={'pos':k2p,'yaw':40}
    a=fp(cam,'richkid1',k1); b=fp(cam,'richkid2',k2); s=pp(cam,SLOT); bo=pp(cam,(-40.75,0.26,2.15))
    if all(110<q[0]<890 and 790<q[1]<1300 for q in (a,b)) and a[0]-a[2]*0.9>s[0]+60 and s[1]>710 and b[0]+b[2]*0.6<s[0] and bo[1]<1600:
      res.append((min(a[2],b[2]),(x,y,z),(tx,ty),fov,a,b,s,bo))
res.sort(key=lambda r:-r[0]); [print(r) for r in res[:8]]
