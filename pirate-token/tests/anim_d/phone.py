import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import Renderer, mat_trs
from PIL import Image
import shots_d as D, avatar as A, props as P, props_pt as PT, set_shop as SH
R=Renderer(540,960)
V=[((110,8),(0,0.75,-0.45),(-8,-6,0)),((105,4),(0,0.8,-0.5),(-12,-4,6)),((115,10),(0.05,0.7,-0.5),(-6,-8,-5))]
ims=[]
for arm,off,rot in V:
    mp=D.milo_shop(59.0,'nervous_smile'); mp['arm_r']=arm
    H=A.hand_matrix('milo',mp,'r'); f=H[:3,3]
    items=SH.shop_interior(0.0,59.0)+A.avatar_items('milo',mp)+P.prop('phone',m=mat_trs(tuple(f+off),rot),screen='msg',scale=1.3)
    cam=dict(D.CAM10_COVER); cam['fov']=30; cam['target']=(0.8,4.8,-299.4)
    ims.append(R.render({'cam':cam,'items':items,**SH.shop_look(D.MILO_SHOP,18)}))
sh=Image.new('RGB',(540*len(ims),960))
for i,im in enumerate(ims): sh.paste(im,(i*540,0))
sh.save('/home/user/xolefray/pirate-token/tests/anim_d/phone.png')
