import sys, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import props_food as F, avatar as A
from engine import project
V=np.array(F.FOOD['vending']); zf=V[2]+1.0
pose=A.crouch({'pos':(-1.3,0.08,0.5),'yaw':90}); pose.update(arm_l=(70,-4),arm_r=(70,-4),head_yaw=40,head_pitch=-10)
hc=np.array(A.head_center('stu5',pose)); ht=np.array(A.head_top('stu5',pose))
rng=np.random.default_rng(2); res=[]; import collections; cnt=collections.Counter()
for i in range(200000):
    pos=np.array([rng.uniform(-2,4),rng.uniform(0.4,3.5),rng.uniform(6,16)])
    tgt=np.array([rng.uniform(-0.5,2.5),rng.uniform(2.5,6),0.9]); fov=rng.uniform(44,72)
    c={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    hb=max(project(c,(V[0]+s,5.46,zf))[1] for s in (-1.5,1.5)); htp=min(project(c,(V[0]+s,6.06,zf))[1] for s in (-1.5,1.5))
    if hb>480: cnt['hb']+=1; continue
    f=project(c,hc); a=project(c,hc+[0,.6,0]); b=project(c,hc-[0,.6,0]); fs=abs(a[1]-b[1])
    if fs<60 or project(c,ht)[1]<700 or not 120<f[0]<900: cnt['face']+=1; continue
    xs=[project(c,(x,y,z))[0] for x in (V[0]-1.75,V[0]+1.75) for y in (0.1,6.1) for z in (zf,zf-2)]
    if min(xs)<45 or max(xs)>1035: cnt['mach']+=1; continue
    xl=project(c,(-2.7,3,0.25))[0]
    if xl<45: cnt['xl']+=1; continue
    bag=project(c,F.stuck_bag_point(F.FOOD['vending'],0,0))
    res.append((-fs,round(fs),round(f[0]),round(f[1]),round(hb),[round(x,2) for x in pos],[round(x,2) for x in tgt],round(fov,1),[round(bag[0]),round(bag[1])]))
res.sort(); print(len(res), cnt)
for r in res[:8]: print(r[1:])
