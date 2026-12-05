import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import numpy as np, shots_b as S, avatar as A, timing
from engine import project
CUE,CUT=timing.CUE,timing.CUT
g=CUT['S04'][0]; worst=[9e9,0,9e9,0]
while g<CUE['s04_b2']:
    fr=S.s04(0,g); d=fr['_dbg']; cam=d['cam']; p=d['pose']
    ht=project(cam,A.head_top('grandma',p))[1]; fi=S.face_info(cam,'grandma',p)
    cb=max(project(cam,(-21.4+dx,0.5,-10.2+dz))[1] for dx in (-0.9,0.9) for dz in (-0.5,0.5))
    print(f'{g:.2f} hair {ht:.0f} face {fi} chestbase {cb:.0f}')
    g+=0.2
