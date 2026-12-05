import sys, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import props_food as F, avatar as A
from engine import project
V=np.array(F.FOOD['vending']); zf=V[2]+1.0
X0=float(sys.argv[1]) if len(sys.argv)>1 else -1.3
Z0=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
pose=A.crouch({'pos':(X0,0.08,Z0),'yaw':90}); pose.update(arm_l=(70,-4),arm_r=(70,-4),head_yaw=40,head_pitch=-10)
hc=np.array(A.head_center('stu5',pose)); ht=np.array(A.head_top('stu5',pose))
rng=np.random.default_rng(2); res=[]
for i in range(70000):
    pos=np.array([rng.uniform(-2,4),rng.uniform(0.3,3.0),rng.uniform(4,14)])
    tgt=np.array([rng.uniform(-0.5,2.5),rng.uniform(2.5,7),0.9]); fov=rng.uniform(50,90)
    c={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    hb=max(project(c,(V[0]+s,5.46,zf))[1] for s in (-1.5,1.5)); htp=min(project(c,(V[0]+s,6.06,zf))[1] for s in (-1.5,1.5))
    if htp<170: continue
    f=project(c,hc); a=project(c,hc+[0,.6,0]); b=project(c,hc-[0,.6,0]); fs=abs(a[1]-b[1])
    if fs<140 or not 120<f[0]<900: continue
    xs=[project(c,(x,y,z))[0] for x in (V[0]-1.75,V[0]+1.75) for y in (0.1,6.1) for z in (zf,zf-2)]
    if min(xs)<45 or max(xs)>1035: continue
    xl=min(project(c,(X0-1.4,y,Z0))[0] for y in (0.1,3))
    if xl<45: continue
    sc=max(hb-468,0)+max(730-project(c,ht)[1],0)
    res.append((sc,round(fs),round(f[0]),round(f[1]),round(hb),round(project(c,ht)[1]),[round(x,2) for x in pos],[round(x,2) for x in tgt],round(fov,1)))
res.sort(); print(len(res))
for r in res[:6]: print(r)
