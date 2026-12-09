import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C
from engine import Renderer
from timing import CUE
from PIL import Image
R=Renderer(540,960)
tiles=[]
F=np.array(C.IA['face'])
for off,mx,lane in [((6.0,-0.6,1.0),-24.0,1),((6.0,0.4,1.0),-20.0,1),((6.0,0.6,1.0),-26.0,1),((6.5,0.8,0.5),-22.0,1)]:
    C.S09C_POS1=tuple(F+np.array(off)); C.FINAL_CUP=0.65
    m=list(C.MAM_AT_FREEZE); m[lane]=mx; C.MAM_AT_FREEZE=tuple(m)
    fr=C.s09(0,CUE['freeze']); print(off,mx,fr['_dbg'])
    fr=dict(fr); fr.pop('overlay',None); fr.pop('_dbg',None)
    tiles.append(R.render(fr))
W=Image.new('RGB',(540*len(tiles),960))
for i,t in enumerate(tiles): W.paste(t,(540*i,0))
W.save('/home/user/xolefray/freeze/tests/anim_c/fin_try.png')
