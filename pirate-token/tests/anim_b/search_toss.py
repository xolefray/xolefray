import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import numpy as np, shots_b as S, timing
from engine import project
CUE=timing.CUE

def bbox(g):
    fr=S.s04(0,g); cam=fr['cam']; pic=S._grandma(g)[1]; pts=[]
    for it in pic:
        m=np.array(it['m'])
        for c in np.array(np.meshgrid([-.5,.5],[-.5,.5],[-.5,.5])).T.reshape(-1,3):
            w=m@np.array([*(c*np.array(it['size'])),1]); pts.append(project(cam,tuple(w[:3])))
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    return min(xs),max(xs),min(ys),max(ys),cam
res=[]
for lx in (-21.0,-20.5,-20.0,-19.5):
  for lz in (-9.4,-8.8,-8.2,-7.6):
    for th in (0.3,0.6):
     for to in (1.5,2.5,3.5):
      S.TOSS_OUT=to
      S.PIC_LAND=(lx,0.03,lz); S.TOSS_H=th
      bad=0
      g=CUE['s04_knees']+0.05
      while g<CUE['s04_knees']+0.05+S.TOSS_T:
          x0,x1,y0,y1,_=bbox(g)
          if y0<700 and y1>480 and x0<800 and x1>0: bad+=1
          g+=0.02
      x0,x1,y0,y1,cam=bbox(CUE['s04_slam']-0.3)
      fr=S.s04(0,CUE['s04_slam']-0.3); c=project(fr['cam'],(lx,0.1,lz+0.95))
      res.append((bad,to,round(c[1]),round(c[0]),lx,lz,th,round(x0),round(x1),round(y0),round(y1)))
res.sort(key=lambda r:(r[0],abs(r[1]-1450)))
for r in res[:12]: print(r)
