import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np
import shots_c as X, frame
from set_safehouse import BASE as B
from PIL import Image, ImageDraw
H=np.array(B['milo_head']); G=np.array(B['glass_spot'])+np.array((0,0.3,0))
def mid(w): return tuple(H*(1-w)+G*w)
cands={
 'A':dict(STARE_YAW=-40.0,STARE_LOOK=(0.75,-0.45)),
 'B':dict(STARE_YAW=-40.0,STARE_LOOK=(-0.75,-0.45)),
 'C':dict(STARE_YAW=-30.0,STARE_LOOK=(0.0,-0.6)),
}
tiles=[]
for k,v in cands.items():
    for a,b in v.items(): setattr(X,a,b)
    fr=X._s08_a(41.4)
    print(k, fr['_dbg'])
    img=frame.renderer(540,960).render(fr)
    ImageDraw.Draw(img).text((10,10),k,fill='white')
    tiles.append(img)
W=Image.new('RGB',(540*len(tiles),960))
for i,t in enumerate(tiles): W.paste(t,(540*i,0))
W.crop((0,0,540*len(tiles),400)).save('/home/user/xolefray/choke/tests/anim_c/cands.png')
