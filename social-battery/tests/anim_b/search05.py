import sys; sys.path.insert(0,'/home/user/xolefray/social-battery/tests/anim_b'); sys.path.insert(0,'/home/user/xolefray/social-battery')
from aim import aim
from engine import project
import itertools
TE=(-3.6,6.1,-38); TB=(-3.6,3.5,-38)
M1=(-5.9,1.6,-38.6); M2=(-5.9,1.6,-40.2)
res=[]
for sax,saz in itertools.product([-2.6,-2.0,-1.4,-0.8],[-37.0,-36.0,-35.0,-34.0]):
  for c2x,c2z in itertools.product([-5.9,-5.0,-4.0],[-46.5,-47.5,-48.5]):
    fov=54
    for wantx in [760,820]:
      t=aim((c2x,1.5,c2z),fov,M2,(wantx,1380)); cam={'pos':(c2x,1.5,c2z),'target':t,'fov':fov}
      sa=project(cam,(sax,4.3,saz)); te=project(cam,TE); tb=project(cam,TB)
      if not (130<sa[0]<480 and 820<sa[1]<1150): continue
      sep=abs(sa[0]-tb[0])
      res.append((round(sep),(sax,saz),(c2x,c2z),wantx,t,[round(v) for v in sa[:2]],[round(v) for v in tb[:2]],[round(v) for v in te[:2]]))
res.sort(key=lambda r:-r[0])
for r in res[:12]: print(r)
