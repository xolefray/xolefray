import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import shots_b as B, frame
from PIL import Image
poss=[(-2.0,7.0,-1.0),(-0.5,6.5,-1.5),(-3.5,6.5,0.5)]
ims=[]
for p in poss:
    B.CAM_S04_C_POS=p; B.CAM_S04_C_FOV=58.0; B.CAM_S04_C_HXY=(600,960)
    img,_,_=frame.compose(23.3,captions=False); ims.append(img.resize((270,480)))
    fr=B._s04_c(23.3); print(p, fr['_dbg'])
sh=Image.new('RGB',(270*len(ims),480))
for i,im in enumerate(ims): sh.paste(im,(270*i,0))
sh.save('/home/user/xolefray/choke/tests/anim_b/wcam.png')
