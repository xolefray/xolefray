import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, toon as T
from timing import CUE
g=CUE['s08_b3']+0.3
p=C._milo08(g)
tip=np.array(T.tongue_tip('milo',p))
crew=[C._crew_pose(0,g,'angry',tip+np.array([-0.25,-0.35,0.1]),'r'),
      C._crew_pose(1,g,'worried',np.array(T.hand_matrix('milo',p,'l'))[:3,3]+np.array([-0.3,-1.2,0.0]),'r')]
for off in [(-1,0.5,10),(0,0.5,10),(1,0.5,11),(-2,1,10),(1.5,0.8,12),(0.5,0.3,8)]:
  for fov in (40,48):
    c=C.aim(tuple(C.FACE08+np.array(off)),T.head_center('milo',p),fov,(680,470))
    print(off,fov,C.face_px(c,'milo',p),C.face_px(c,'parka1',crew[0]),C.face_px(c,'parka2',crew[1]),C.pt_px(c,tuple(tip)))
print('---')
pc=np.array(C.PAC['platform']); ex=np.array(C.I._PL['ex']); ez=np.array(C.I._PL['ez'])
fm=np.array(C.PAC['face'])
for dx,dz in [(1.05,-0.85),(1.2,-1.6),(0.3,-1.6),(1.1,1.7),(0.2,1.6),(-0.5,0.9)]:
    pos=pc+ex*dx+ez*dz; pos[1]=C.PAC['platform_y']
    d=fm-pos; yaw=np.degrees(np.arctan2(d[0],d[2]))
    q={'pos':tuple(pos),'yaw':yaw}
    for off,fov in [((0,0.5,10),48),((1,0.5,11),48),((-1.5,0.8,10),46)]:
        c=C.aim(tuple(C.FACE08+np.array(off)),T.head_center('milo',p),fov,(680,470))
        print((dx,dz),off,C.face_px(c,'parka1',crew[0]),C.face_px(c,'parka2',q))
