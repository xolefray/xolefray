import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import importlib, set_school as S, avatar as A
from engine import project
H=S.HALL
checks={'carry_front':[(-2.7,0,-31),(2.7,0,-31),(0,0,-40),(0,0,-22)],'locker_medium':[H['milo_locker']],'corner_ots':[H['corner_peek']],
 'floor_low':[H['teacher_spot']],'box_side':[(2.4,0,-60)],'door_low':[H['exit_stand']],'ambush_medium':[H['ambush'],H['kevin_ambush']],
 'crowd_wide':[(0,0,-30),(0,0,-60)],'ambush_wide':[H['ambush']]}
for k,pts in checks.items():
    c=S.CAMS[k]; r=[]
    for p in pts:
        ht=project(c,(p[0],5.7,p[2])); hc=project(c,(p[0],4.6,p[2])); ft=project(c,(p[0],0,p[2]))
        r.append(f'top {ht[0]:.0f},{ht[1]:.0f} headc y{hc[1]:.0f} feet y{ft[1]:.0f} ht {ft[1]-ht[1]:.0f}')
    print(k, ' | '.join(r))
