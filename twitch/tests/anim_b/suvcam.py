import sys; sys.path.insert(0,'/home/user/xolefray/twitch')
import numpy as np, shots_b as B, toon as T, props_tw as TW
from engine import project, trans, rot_y
def corners(C,p,yaw):
    R=rot_y(yaw)[:3,:3]; out=[]
    for x in (-6.5,6.5):
        for z in (-2.8,2.8):
            for y in (0,5.3):
                out.append(project(C, tuple(np.array(p)+R@np.array([x,y,z])))[:2])
    a=np.array(out); return a.min(0).round(), a.max(0).round()
MP=(9.0,0.35,19.7)
for pos,fov,hxy in [((10.0,4.3,14.7),66,(620,640)),((10.6,4.6,14.7),60,(640,620)),((11.5,3.6,14.8),64,(680,640))]:
    q=B.milo_lot(yaw=175, pos=MP)
    C=B.aim(pos,T.head_center('milo_tired',q),fov,hxy)
    print(pos,fov,'milo',B.face_px(C,'milo_tired',q),'feet',np.round(project(C,MP)[:2]),'suv',corners(C,B.SUV_STOP,180),'door',np.round(project(C,TW.suv_door_point(B.SUV_STOP,180))[:2]))
