import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_a as S, props_pt as PT, avatar as A, numpy as np
from engine import project
gy=60
pose0=PT.swing_pose({'pos':S.G_POS,'yaw':gy},0.0)
tips=[PT.swing_tip('blondie',PT.swing_pose({'pos':S.G_POS,'yaw':gy},p)) for p in np.linspace(0.2,0.45,8)]
cp=S.add(S._impact_xz(S.G_POS,gy),S.scl(S.fwd_of(gy),0.25))
imp=PT.swing_tip('blondie',PT.swing_pose({'pos':S.G_POS,'yaw':gy},0.5))
for d,ty,lat,fov in [(15.0,3.3,0.8,40.5),(15.0,3.4,0.8,40.5),(14.4,3.4,0.8,40.5),(15.3,3.35,0.85,41)]:
    dirv=np.array(S.fwd_of(80)); right=np.array((dirv[2],0,-dirv[0]))
    tgt=np.array((40.3,ty,8.0))+right*lat
    pos=tgt+dirv*d; pos[1]=1.0
    cam={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    f=S.face_px(cam,'blondie',pose0)
    feet=project(cam,S.G_POS)[1]
    pts=[project(cam,S.add(cp,(dx*0.92,0,dz*0.92))) for dx in (-1,1) for dz in (-1,1)]
    top=min(project(cam,S.add(cp,(dx*0.92,1.67,dz*0.6)))[1] for dx in (-1,1) for dz in (-1,1))
    print(d,ty,lat,fov,[round(v,2) for v in pos],[round(v,2) for v in tgt],f,round(feet),'chest b',round(max(p[1] for p in pts)),'top',round(top),'xl',round(min(p[0] for p in pts)),'tipx',round(max(project(cam,t)[0] for t in tips)),'imp',[round(v) for v in project(cam,imp)[:2]])
