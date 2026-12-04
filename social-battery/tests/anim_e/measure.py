import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import avatar as A, set_yard as Y, overlay as O
from engine import project
def face(cam, st, p):
    hc=A.head_center(st,p); ht=A.head_top(st,p)
    a=project(cam,hc); b=project(cam,ht)
    return (round(a[0]),round(a[1]),round(abs(a[1]-b[1])*2))
ms=Y.YARD['milo_stand']; sp=Y.YARD['sit_pos']
mp=A.frozen_wave({'pos':ms,'yaw':75})
my=A.sit({'pos':(sp[0],0,sp[2]),'yaw':0,'head_yaw':-30,'head_pitch':-12},2.0)
for n in Y.CAMS:
    cam=Y.CAMS[n]
    b=O.battery_badge(cam,'milo',mp,0,0); bm=O.battery_badge(cam,'maya',my,1,0)
    print(n,'milo',face(cam,'milo',mp),b and (tuple(map(round,b['xy'])),round(b['scale'],2)),'maya',face(cam,'maya',my), bm and (tuple(map(round,bm['xy'])),round(bm['scale'],2)), 'hand', [round(v) for v in project(cam, A.hand_matrix('milo',mp,'r')[:3,3])[:2]])
