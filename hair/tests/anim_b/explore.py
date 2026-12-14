import sys; sys.path.insert(0,'/home/user/xolefray/hair')
import shots_b as SB, toon as T, numpy as np
from engine import project
import set_block as B
BK=B.BLOCK
bb=BK['building_base']
for pos,fov,xy in [((3,7,58),46,(530,1080)),((3,9,66),42,(530,1080)),((2,4,52),50,(530,1080))]:
    c=SB.aim(pos,bb,fov,xy)
    print('B',pos,fov,[tuple(round(v) for v in project(c,SB.add(bb,d))[:2]) for d in [(-9,0,0),(9,0,0),(0,32.4,0),(0,42,-3),(-14,0,0),(14,0,0)]])
qn=SB.neighbor_q(0); nh=T.head_center('neighbor',qn)
for pos in [(-2.5,2.6,10.5),(-2.2,2.2,10.0),(-3.0,2.4,11.0)]:
  for fov in (50,):
    c=SB.aim(pos,SB.tw(nh,2.5),fov,(330,880))
    qm=SB.milo_q(0)
    print('D',pos,fov,'nb',SB.face_px(c,'neighbor',qn,2.5),'milo',SB.face_px(c,'milo_biz',qm,2.5),'tip',SB.pt_px(c,T.cowlick_tip('milo_biz',qm),tilt=2.5),'hole',SB.pt_px(c,SB.HOLE_O,tilt=2.5),'ll',SB.face_px(c,'landlord',{'pos':SB.LL_DOOR,'yaw':SB.LL_DOOR_YAW},2.5))
