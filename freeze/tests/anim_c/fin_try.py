import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C
from engine import Renderer
from timing import CUE
from PIL import Image
R=Renderer(540,960)
tiles=[]
F=np.array(C.FACE09)
V=[((6.5,-0.65,1.08),-20.0,(380,440)),((6.5,-0.2,1.08),-22.0,(380,440)),((6.5,0.2,1.6),-24.0,(380,440)),((7.0,-0.4,2.0),-26.0,(380,430))]
for off,mx,hxy in V:
    C.S09C_POS1=tuple(F+np.array(off)); C.S09C_HXY1=hxy
    C.MAM_AT_FREEZE=(C.MAM_AT_FREEZE[0],mx)
    fr=C.s09(0,CUE['freeze']); print(off,mx,fr['_dbg'])
    fr=dict(fr); fr.pop('overlay',None); fr.pop('_dbg',None)
    tiles.append(R.render(fr))
W=Image.new('RGB',(540*len(tiles),960))
for i,t in enumerate(tiles): W.paste(t,(540*i,0))
W.save('/home/user/xolefray/freeze/tests/anim_c/fin_try.png')
