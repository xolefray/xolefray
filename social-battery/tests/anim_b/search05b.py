import sys; sys.path.insert(0,'/home/user/xolefray/social-battery/tests/anim_b'); sys.path.insert(0,'/home/user/xolefray/social-battery')
from aim import aim
from engine import project
import itertools, numpy as np
TE=(-3.6,6.1,-38)
res=[]
def segdist(a,b,p):
    a=np.array(a);b=np.array(b);p=np.array(p);d=b-a;t=np.clip(np.dot(p-a,d)/np.dot(d,d),0,1);return np.linalg.norm(a+t*d-p)
for cx,cz,cy,fov in itertools.product([4.0,5.0,5.8],[-44.0,-46.0,-48.0,-50.0],[7.0,8.5],[50,56,62]):
  pos=(cx,cy,cz)
  t=aim(pos,fov,(-4.4,3.2,-37.0),(540,1180)); cam={'pos':pos,'target':t,'fov':fov}
  P=lambda q: project(cam,q)[:2]
  te=P(TE); m1=P((-5.9,1.6,-38.6)); m2=P((-5.9,1.6,-39.4))
  occl=segdist((cx,cz),(-5.9,-39.0),(-3.6,-38.0))
  if occl<1.2: continue
  for sa_ in [(-5.3,-32.0),(-4.9,-32.5),(-5.0,-31.0)]:
    sa=P((sa_[0],4.6,sa_[1]))
    for sb_ in itertools.product([-2.6,-1.8,-1.0,-0.2],[-42,-41,-40,-36,-35,-34,-33]):
      if np.hypot(sb_[0]+3.6,sb_[1]+38)<2.0: continue
      sb=P((sb_[0],4.6,sb_[1]))
      H=[te,sa,sb]
      if not all(120<h[0]<870 and 800<h[1]<1460 for h in H+[m1,m2]): continue
      ok=min(max(abs(a[0]-b[0])/230, abs(a[1]-b[1])/170) for a,b in itertools.combinations(H+[m1],2))
      res.append((round(ok,2),pos,fov,sa_,sb_,[tuple(round(v) for v in h) for h in H+[m1,m2]],t))
res.sort(key=lambda r:-r[0])
for r in res[:10]: print(r)
