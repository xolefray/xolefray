import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import shots_b as B, toon as T, set_restaurant as S
from timing import CUT
q=B.milo_flop(CUT['S04'][1]-0.5); hc=T.head_center('milo_suit',q)
for pos in [(-2.0,4.2,-1.5),(-1.0,4.6,-0.5),(-3.0,4.4,0.0),(0.5,4.4,0.5)]:
  for fov in (50,58):
    c=B.aim(pos,hc,fov,(700,1000))
    print(pos,fov,B.face_px(c,'milo_suit',q),[B.pt_px(c,w['center'],2.0) for w in S.REST['windows']])
