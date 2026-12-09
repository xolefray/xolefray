import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, toon as T
from timing import CUE
g=CUE['s08_b3']+0.3
for yaw in (30,45,60):
  C.MILO08_YAW=yaw
  p=C._milo08(g)
  tip=np.array(T.tongue_tip('milo',p))
  crew=[C._crew_pose(0,g,'angry',tip+np.array([-0.25,-0.35,0.1]),'r')]
  hm=np.array(T.hand_matrix('parka1',crew[0],'r'))[:3,3]
  for off in [(8,1,1),(8,1,3),(7,1,4)]:
    c=C.aim(tuple(C.FACE08+np.array(off)),T.head_center('milo',p),40,(660,600))
    print(yaw,off,C.face_px(c,'milo',p),C.face_px(c,'parka1',crew[0]),C.pt_px(c,tuple(tip)),'hand-tip',np.linalg.norm(hm-tip).round(2))
