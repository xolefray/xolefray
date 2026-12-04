import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import shots_e as E, avatar as A, numpy as np
from engine import project
for g in (43.75,44.0,44.3,44.6,45.3,45.6,45.84,46.0,46.5):
    c=E._s12_close(0,g)['cam']
    q,kp=E._maya_arm(g)
    sh=A.back_matrix('maya',q)[:3,3]; hc=A.head_center('maya',q); f=A.hand_matrix('maya',q,'l')[:3,3]
    P=lambda p:[round(v) for v in project(c,tuple(p))[:2]]
    print(g,'torso',P(sh),'head',P(hc),'fist',P(f),'knock',P(kp))
