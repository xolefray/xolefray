import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import Renderer, mat_trs, project
from PIL import Image, ImageDraw
import shots_d as D, avatar as A, props as P, creatures as C, props_pt as PT, set_shop as SH
R=Renderer(432,768)
V=[(105,4),(125,0),(135,-8),(145,-14),(120,10)]
ims=[]
for arm in V:
    mp=D.milo_shop(59.0,'nervous_smile'); mp['arm_r']=arm
    kp=D.kevin_shop(59.0)
    items=D.shop_items(59.0,mp,kp,1.0)
    f=A.hand_matrix('milo',mp,'r')[:3,3]; ph=D.add(f,(-0.1,0.8,-0.5))
    items+=P.prop('phone',m=mat_trs(ph,(-12,-4,6)),screen='msg',scale=1.3)
    cam=D.CAM10_COVER
    im=R.render({'cam':cam,'items':items,**SH.shop_look(D.MILO_SHOP,18)})
    d=ImageDraw.Draw(im); x=950*0.4; d.line([(x,0),(x,768)],fill=(255,0,0)); d.text((4,4),str(arm),fill=(0,0,0))
    print(arm, [round(v) for v in project(cam,f)[:2]], [round(v) for v in project(cam,ph)[:2]])
    ims.append(im)
sh=Image.new('RGB',(432*len(ims),768))
for i,im in enumerate(ims): sh.paste(im,(i*432,0))
sh.save('/home/user/xolefray/pirate-token/tests/anim_d/phone2.png')
