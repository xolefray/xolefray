import sys, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import props_food as F, avatar as A
from engine import project
V=np.array(F.FOOD['vending']); zf=V[2]+1.0
X0,Z0=-1.3,-0.8
pose=A.crouch({'pos':(X0,0.08,Z0),'yaw':90}); pose.update(arm_l=(70,-4),arm_r=(70,-4),head_yaw=-35,head_pitch=-10)
hc=np.array(A.head_center('stu5',pose)); ht=np.array(A.head_top('stu5',pose))
def ev(pos,tgt,fov):
    c={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    hb=max(project(c,(V[0]+s,5.46,zf))[1] for s in (-1.5,1.5)); htp=min(project(c,(V[0]+s,6.06,zf))[1] for s in (-1.5,1.5))
    f=project(c,hc); a=project(c,hc+[0,.6,0]); b=project(c,hc-[0,.6,0]); fs=abs(a[1]-b[1])
    xs=[project(c,(x,y,z))[0] for x in (V[0]-1.75,V[0]+1.75) for y in (0.1,6.1) for z in (zf,zf-2)]
    xl=min(project(c,(X0-1.4,y,Z0))[0] for y in (0.1,3))
    hy=project(c,ht)[1]; fy=max(project(c,(x,0.1,zf))[1] for x in (V[0]-1.7,V[0]+1.7))
    pen=max(hb-462,0)*3+max(722-hy,0)*3+max(160-fs,0)*2+max(60-min(xs),0)*3+max(max(xs)-1020,0)*3+max(70-xl,0)*3+max(htp*-1+175,0)*3+max(fy-1590,0)+max(f[0]-880,0)+max(150-f[0],0) - 0.3*fs + abs(fov-62)*1
    me=project(c,(V[0]-1.7,4.2,zf))[0]; bag=project(c,F.stuck_bag_point(F.FOOD['vending'],0,0))
    pen+=max(f[0]+fs*0.6-me,0)*4+max(f[0]+260-bag[0],0)*2
    return pen,(round(me),round(bag[0]),round(bag[1]),round(fs),round(f[0]),round(f[1]),round(hb),round(htp),round(hy),round(min(xs)),round(max(xs)),round(xl),round(fy))
rng=np.random.default_rng(5)
best=(np.array([-1.5,1.0,9.0]),np.array([1.0,2.8,0.9]),62.0); bp=ev(*best)
for i in range(6000):
    s=0.4 if i<3000 else 0.15
    cand=(best[0]+rng.normal(0,s,3),best[1]+rng.normal(0,s,3)*[1,1,0],best[2]+rng.normal(0,2*s))
    if cand[0][1]<0.6 or cand[2]>75: continue
    e=ev(*cand)
    if e[0]<bp[0]: best,bp=cand,e
print(bp,[round(x,2) for x in best[0]],[round(x,2) for x in best[1]],round(best[2],1))
