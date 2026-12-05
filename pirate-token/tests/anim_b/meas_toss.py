import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import numpy as np, shots_b as S, timing
from engine import project
CUE=timing.CUE
g=CUE['s04_knees']-0.05
while g<CUE['s04_slam']+0.4:
    fr=S.s04(0,g); cam=fr['cam']
    pose,pic,door,fx=S._grandma(g)
    pts=[]
    for it in pic:
        m=it.get('m') if isinstance(it,dict) else None
        if m is not None:
            m=np.array(m); 
            for c in [(-.5,-.5,-.5),(.5,.5,.5),(-.5,.5,.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,-.5,.5),(.5,-.5,.5),(-.5,.5,-.5)]:
                w=m@np.array([*(np.array(c)*np.array(it['size'])),1]); pts.append(project(cam,tuple(w[:3])))
    if pts:
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        print(f'{g:.2f} x {min(xs):.0f}-{max(xs):.0f} y {min(ys):.0f}-{max(ys):.0f}')
    g+=0.05
