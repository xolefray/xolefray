import sys, math; sys.path.insert(0,'/home/user/xolefray/heist')
import numpy as np, shots_b as B
S=B.STOP_POS
res=[]
for az in (0,10,20):
  for el in (10,13,16,20):
    for D in range(26,52,3):
      for fov in (50,56,62,68):
        a=math.radians(az); e=math.radians(el)
        pos=np.array(S)+np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])*D
        c=B.aim(tuple(pos),tuple(np.array(S)+np.array([0,1,0])),fov,(530,640))
        car=B.pt_px(c,(S[0],2.4,S[2]),4.6)
        crs=[B.pt_px(c,(s['pos'][0],2.0,s['pos'][2]),4.6) for s in B.CRUISERS]
        low=max(p[1]+p[2]*0.5 for p in crs)
        inside=sum(1 for p in crs if 0<p[0]<1080)
        if car[2]>=150 and low<1150 and inside>=4:
          res.append((inside, car[2], az,el,D,fov, round(low), [ (p[0],p[1]) for p in crs]))
res.sort(key=lambda r:(-r[0],-r[1]))
for r in res[:12]: print(r)
