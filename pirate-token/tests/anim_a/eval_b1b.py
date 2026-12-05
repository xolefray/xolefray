import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_a as S, props_pt as PT, avatar as A, numpy as np, itertools
from engine import project
gy=60
pose5=PT.swing_pose({'pos':S.G_POS,'yaw':gy},0.5)
cp=S.add(S._impact_xz(S.G_POS,gy),S.scl(S.fwd_of(gy),0.25))
imp=PT.swing_tip('blondie',pose5)
res=[]
for vy,d,h,ty,lat,fov in itertools.product((70,80,90,100),(7,8,9,10),(0.6,1.0),(2.0,2.4,2.8),(-1,-0.5,0,0.5,1.0),(40,46)):
    dirv=np.array(S.fwd_of(vy)); right=np.array((dirv[2],0,-dirv[0]))
    base=np.array(S.lerp(cp,S.G_POS,0.4)); base[1]=ty
    tgt=base+right*lat
    pos=tgt+dirv*d; pos[1]=h
    cam={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    (fx,fy),fs,_=S.face_px(cam,'blondie',pose5)
    ip=project(cam,imp)
    pts=[project(cam,S.add(cp,(dx*0.92,0,dz*0.92))) for dx in (-1,1) for dz in (-1,1)]
    xl=min(p[0] for p in pts); xr=max(p[0] for p in pts); cb=max(p[1] for p in pts)
    err=abs(ip[1]-1200)/40+max(0,760-fy)/20+max(0,fy-900)/20+abs(fx-640)/80+max(0,90-xl)/10+max(0,xr-940)/10+abs(cb-1560)/60+max(0,200-fs)/10
    res.append((round(err,2),vy,d,h,ty,lat,fov,(fx,fy),fs,[round(v) for v in ip[:2]],round(xl),round(xr),round(cb),[round(v,2) for v in pos],[round(v,2) for v in tgt]))
res.sort()
for r in res[:8]: print(r)
