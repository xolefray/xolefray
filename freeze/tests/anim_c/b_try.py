import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C
from engine import Renderer
from timing import CUE
from PIL import Image
R=Renderer(360,640)
V=[((4.6,4.7,1.2),(52,50),(560,600)),((-4.6,4.7,1.2),(52,50),(520,600)),((4.2,4.4,2.2),(52,50),(560,600)),((4.6,4.9,0.2),(52,50),(560,600))]
tiles=[]
g=CUE['s07_b2']+0.6
for pos,fov,hxy in V:
    C.S07B_POS=pos; C.S07B_FOV=fov; C.S07B_HXY=hxy
    fr=C.s07(0,g); print(pos,fr['_dbg'])
    fr=dict(fr); fr.pop('overlay',None); fr.pop('_dbg',None)
    tiles.append(R.render(fr))
W=Image.new('RGB',(360*len(tiles),640))
for i,t in enumerate(tiles): W.paste(t,(360*i,0))
W.save('/home/user/xolefray/freeze/tests/anim_c/b_try.png')
