import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_a as S, props_pt as PT, avatar as A, numpy as np, itertools
from engine import project
pos0=np.array((56.7,1.6,9.93)); tgt0=np.array((40.32,3.3,7.95))
res=[]
for gy in (36,44,52,60):
  pose0=PT.swing_pose({'pos':S.G_POS,'yaw':gy},0.0)
  tips=[PT.swing_tip('blondie',PT.swing_pose({'pos':S.G_POS,'yaw':gy},p)) for p in np.linspace(0.2,0.45,8)]
  cp=S.add(S._impact_xz(S.G_POS,gy),S.scl(S.fwd_of(gy),0.25))
  for vy,d,h,ty,lat,fov in itertools.product((80,86),(14,15.5,17),(1.0,1.8),(2.8,3.2,3.6,4.0),(-1.0,-0.5,0.0,0.5,1.0),(40,42)):
    dirv=np.array(S.fwd_of(vy)); right=np.array((dirv[2],0,-dirv[0]))
    tgt=np.array((40.3,ty,8.0))+right*lat
    pos=tgt+dirv*d; pos[1]=h
    cam={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    (fx,fy),fs,_=S.face_px(cam,'blondie',pose0)
    feet=project(cam,S.G_POS)[1]
    cb=max(project(cam,S.add(cp,(dx*0.92,0,dz*0.92)))[1] for dx in (-1,1) for dz in (-1,1))
    cl=min(project(cam,S.add(cp,(dx,0,dz)))[0] for dx in (-1,1) for dz in (-1,1))
    tx=max(project(cam,t)[0] for t in tips)
    err=abs(fy-795)/30+abs(feet-1530)/30+abs(cb-1560)/40+max(0,195-fs)/5+max(0,tx-950)/10+max(0,70-cl)/10+max(0,fx-830)/20
    res.append((round(err,2),gy,vy,d,h,ty,lat,fov,(fx,fy),fs,round(feet),round(cb),round(cl),round(tx),[round(v,2) for v in pos]))
res.sort()
for r in res[:10]: print(r)
