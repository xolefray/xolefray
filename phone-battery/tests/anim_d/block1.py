import sys; sys.path.insert(0,'/home/user/xolefray/phone-battery')
from engine import Renderer, project
import avatar as A, world, set_town as T, set_phone as SP
from PIL import Image
R=Renderer(540,960)
def town(): return list(T.town_items())+list(world.town_sky(mansion=False))
def fpx(cam,st,p):
    a=project(cam,A.head_center(st,p)); b=project(cam,A.head_top(st,p)); return round(a[0]),round(a[1]),round(abs(a[1]-b[1])*2)
ims=[]
variants=[
 ((12,4.6,7.0),(0,6.6,7.0),40, (0,0.0,7.0), 90),
 ((10,4.6,9.0),(0,6.4,6.0),40, (0,0.0,7.0), 75),
 ((0,4.4,18.0),(0,6.6,7.0),40, (0,0.0,7.0), 0),
 ((14,5,5.0),(0,7.0,7.0),40, (0,0.0,7.0), 100),
]
for cp,ct,fov,mp,yaw in variants:
    cam={'pos':cp,'target':ct,'fov':fov}
    p={'pos':mp,'yaw':yaw,'face':'stunned'}
    d=SP.aim_dir(cam,540,320); size=420/SP.sun_px(cam,d,1.0,61)[2]
    it=town()+A.avatar_items('milo',p)+SP.battery_sun(cam,61,0.3,dir=d,size=size)
    fr={'cam':cam,'items':it,**SP.phone_look(61,0.3,center=mp,sun_dir=d)}
    ims.append(R.render(fr)); print(fpx(cam,'milo',p))
W=Image.new('RGB',(len(ims)*544,960))
for i,im in enumerate(ims): W.paste(im,(i*544,0))
W.save('/home/user/xolefray/phone-battery/tests/anim_d/block1.png')
