import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import numpy as np, avatar as A, set_yard as Y
from engine import project
YD=Y.YARD
lie = {'pos': YD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0), 'ground': True}
milo = {'pos': YD['milo_stand'], 'yaw': YD['yaw']['milo_stand'], 'arm_l': (150, 20)}
def rep(c):
    f=lambda p: tuple(int(v) for v in project(c,p)[:2])
    mt=A.head_top('milo',milo); lt=A.head_top('town4',lie); lc=A.head_center('town4',lie)
    print(' milo head', f(A.head_center('milo',milo)), 'badge', f((mt[0],mt[1]+1,mt[2])),
          '| lie head', f(lc), 'badge', f((lc[0],lc[1]+1.6,lc[2])), '| clump', f(Y.HIDE_CLUMP),
          '| feet', f(YD['lie_feet']), 'door', f((0,4,-30)), 'bench R end', f((12.4,2,0)))
for c in eval(sys.argv[1]): print(c); rep(c)
