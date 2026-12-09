import sys; sys.path.insert(0,'/home/user/xolefray/twitch')
import numpy as np, shots_b as B, toon as T
from timing import CUE
g=CUE['w_yacht']
for seat,st,pos,fov,hxy,hy in [(10,'mob2',(4.6,5.3,1.0),26,(380,620),30),(10,'mob2',(5.5,5.6,-1.0),30,(360,600),40),(10,'mob2',(1.5,5.2,2.0),24,(380,600),30),
                               (0,'mob3',(-5.5,5.6,-1.0),30,(720,600),-40),(11,'mob1',(3.0,6.0,3.0),26,(420,560),30)]:
    qa=B.asker(seat,st,g,0,0,head_yaw=hy)
    C=B.aim(pos,T.head_center('milo_tired',B.milo_head()),fov,hxy)
    print(seat,pos,fov,'milo',B.face_px(C,'milo_tired',B.milo_head()),'asker',B.face_px(C,st,qa))
