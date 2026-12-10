import sys, math; sys.path.insert(0,'/home/user/xolefray/heist')
import numpy as np, shots_b as B
from engine import project
S=B.STOP_POS
def ext(c):
    xs=[];ys=[]
    for s in B.CRUISERS:
        y=math.radians(s['yaw']); f=np.array([math.sin(y),0,math.cos(y)]); r=np.array([f[2],0,-f[0]])
        for a in (-6.2,6.2):
            for b in (-2.3,2.3):
                for h in (0,4.7):
                    p=np.array(s['pos'])+f*a+r*b+np.array([0,h,0]); q=project(c,tuple(p)); xs.append(q[0]); ys.append(q[1])
    return min(xs),max(xs),min(ys),max(ys)
for az in (0,20,30,40):
  for el in (22,28,34):
    for D in (70,85,100):
      for fov in (40,48):
        a=math.radians(az); e=math.radians(el)
        pos=np.array(S)+np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])*D
        c=B.aim(tuple(pos),add:=tuple(np.array(S)+np.array([0,1,0])),fov,(505,700))
        x0,x1,y0,y1=ext(c)
        car=B.pt_px(c,(S[0],2.4,S[2]),4.6)
        if True:
          print(az,el,D,fov,[round(v) for v in (x0,x1,y0,y1)],car)
print('---')
for az,el,D,fov,xy in ((25,20,108,46,(505,720)),(25,18,104,46,(505,740)),(30,20,100,48,(500,740)),(20,16,105,46,(505,760))):
    a=math.radians(az); e=math.radians(el)
    pos=np.array(S)+np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])*D
    c=B.aim(tuple(pos),tuple(np.array(S)+np.array([0,1,0])),fov,xy)
    print(az,el,D,fov,[round(v) for v in ext(c)],B.pt_px(c,(S[0],2.4,S[2]),4.6), [round(v,2) for v in c['pos']],[round(v,2) for v in c['target']])
