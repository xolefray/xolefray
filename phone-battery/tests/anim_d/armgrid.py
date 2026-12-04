import sys; sys.path.insert(0,'/home/user/xolefray/phone-battery')
import shots_d as S, avatar as A, critters as C
from engine import Renderer
from PIL import Image
R=Renderer(270,480)
vals=[(0,20),(20,10),(45,15),(60,30),(-10,15),(30,40)]
ims=[]
for v in vals:
    g=95.5
    cam=S._s16_cam_b3(g); mp=S._milo16_crouch(); mp['arm_r']=v
    it=S.town('gold')+A.avatar_items('milo',mp)+C.dog_items(C.dog_frozen({'pos':S.DOG16,'yaw':S.DOGYAW}))
    ims.append(R.render({'cam':cam,'items':it,**S.SP.phone_look(14,g)}))
W=Image.new('RGB',(274*len(ims),480))
for i,im in enumerate(ims): W.paste(im,(i*274,0))
W.save('/home/user/xolefray/phone-battery/tests/anim_d/armgrid.png')
