import sys, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import props_food as F, avatar as A, cast
from engine import project
r=F.cake_rig(F.FOOD['picnic'],F.FOOD['yaw']['picnic'],0.0,0.0)
p=r['pose']; hc=np.array(A.head_center('baker',p))
def face(c):
    a=project(c,hc+[0,.6,0]); b=project(c,hc-[0,.6,0]); m=project(c,hc)
    return m[0],m[1],abs(a[1]-b[1]), m[2] if len(m)>2 else 1
rng=np.random.default_rng(1); best=[]
B=np.array(r['base']); G=np.array(r['gap_point']); T=np.array(r['top'])
for i in range(150000):
    pos=hc+rng.uniform([-6,-3.5,-2],[10,1.5,14])
    tgt=(hc+B)/2+rng.uniform([-3,-1,-3],[3,4,3])
    fov=rng.uniform(40,62)
    c={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    yw=np.radians(p['yaw']+p.get('head_yaw',0)); fd=np.array([np.sin(yw),0,np.cos(yw)]); d=pos-hc; d[1]=0; d/=np.linalg.norm(d)
    if fd@d<0.45: continue
    fx,fy,fs,_=face(c)
    if fs<185 or not (560<fx<860 and 950<fy<1350): continue
    gx,gy=project(c,G)[:2]; tx,ty=project(c,T)[:2]
    # base far rim edges
    if not (1250<gy<1500 and 150<gx<800): continue
    s=abs(tx-180)+abs(ty-470)
    best.append((s,fs,(round(fx),round(fy)),(round(gx),round(gy)),(round(tx),round(ty)),c))
best.sort(key=lambda b:b[0])
for b in best[:8]: print(b[:5], {k:(tuple(round(v,2) for v in x) if isinstance(x,tuple) else round(x,1)) for k,x in b[5].items()})
