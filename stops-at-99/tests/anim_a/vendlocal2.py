import sys, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import props_food as F, avatar as A
from engine import project
V=np.array(F.FOOD['vending']); zf=V[2]+1.0
pose={'pos':F.FOOD['vend_guy_side'],'yaw':90,'arm_l':(82,-4),'arm_r':(82,-4),'bend':6,'leg_l':(14,0),'leg_r':(-18,0),'head_yaw':-35}
hc=np.array(A.head_center('stu5',pose)); ht=np.array(A.head_top('stu5',pose))
def ev(pos,tgt,fov):
    c={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
    htp=min(project(c,(V[0]+s,6.06,zf))[1] for s in (-1.5,1.5))
    f=project(c,hc); a=project(c,hc+[0,.6,0]); b=project(c,hc-[0,.6,0]); fs=abs(a[1]-b[1])
    xs=[project(c,(x,y,z))[0] for x in (V[0]-1.75,V[0]+1.75) for y in (0.1,6.1) for z in (zf,zf-2)]
    xl=min(project(c,(-2.7,y,0.25))[0] for y in (0.1,3,4.5))
    hy=project(c,ht)[1]; fy=max(project(c,(x,0.1,zf))[1] for x in (V[0]-1.7,V[0]+1.7))
    me=project(c,(V[0]-1.7,4.2,zf))[0]; bag=project(c,F.stuck_bag_point(F.FOOD['vending'],0,0))
    pen=max(722-htp,0)*3+max(728-hy,0)*3+max(165-fs,0)*2+max(70-min(xs),0)*3+max(max(xs)-1000,0)*3+max(70-xl,0)*3+max(fy-1580,0)*3+max(f[0]-880,0)+max(150-f[0],0)-0.3*fs+max(f[0]+fs*0.6-me,0)*4
    return pen,dict(fs=round(fs),f=(round(f[0]),round(f[1])),htp=round(htp),hy=round(hy),xs=(round(min(xs)),round(max(xs))),xl=round(xl),fy=round(fy),me=round(me),bag=(round(bag[0]),round(bag[1])))
rng=np.random.default_rng(5)
best=(np.array([0.8,5.0,14.0]),np.array([0.9,3.2,0.9]),50.0); bp=ev(*best)
for i in range(6000):
    s=0.4 if i<3000 else 0.15
    cand=(best[0]+rng.normal(0,s,3),best[1]+rng.normal(0,s,3)*[1,1,0],best[2]+rng.normal(0,2*s))
    if cand[0][1]<0.6 or cand[2]>70: continue
    e=ev(*cand)
    if e[0]<bp[0]: best,bp=cand,e
print(bp,[round(x,2) for x in best[0]],[round(x,2) for x in best[1]],round(best[2],1))
