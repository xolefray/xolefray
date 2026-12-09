import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, toon as T
from timing import CUE
g=CUE['s08_b3']+0.3
for yaw in (-1, 25):
  C.MILO08_YAW=yaw
  p=C._milo08(g)
  tip=np.array(T.tongue_tip('milo',p))
  crew=[C._crew_pose(0,g,'angry',tip+np.array([-0.25,-0.35,0.1]),'r'), C._crew_pose(1,g,'w')]
  print('fwd crew1', T.face_forward('parka1',crew[0]), 'milo fwd', T.face_forward('milo',p))
  for off in [(7,0.8,3),(7,0.8,5),(6,2,6),(8,1,1)]:
    c=C.aim(tuple(C.FACE08+np.array(off)),T.head_center('milo',p),40,(640,520))
    print(yaw,off,C.face_px(c,'milo',p),C.face_px(c,'parka1',crew[0]),C.face_px(c,'parka2',crew[1]),C.pt_px(c,tuple(tip)))
print('---')
C.MILO08_YAW=-1
p=C._milo08(g)
pc=np.array(C.PAC['platform']); ex=np.array(C.I._PL['ex']); ez=np.array(C.I._PL['ez'])
fm=np.array(C.PAC['face'])
for dx,dz in [(1.05,-0.85),(0.2,-1.4),(-0.6,-1.4),(1.05,0.95),(0.0,0.0),(-0.6,0.0)]:
    pos=pc+ex*dx+ez*dz; pos[1]=C.PAC['platform_y']
    q={'pos':tuple(pos),'yaw':90}
    for off,fov in [((8,1,1),40),((8,1,1),46),((9,1.5,2),44)]:
        c=C.aim(tuple(C.FACE08+np.array(off)),T.head_center('milo',p),fov,(660,520))
        print((dx,dz),off,fov,C.face_px(c,'milo',p),C.face_px(c,'parka1',crew[0]),C.face_px(c,'parka2',q))
