import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import Renderer, project
import creatures as C, props_pt as PT
from world import look
from PIL import Image
R=Renderer(360,640)
ims=[]
for pitch,lift in [(0,0),(20,0.3),(35,0.5),(35,0.5)]:
    kp={'pos':(0,lift,0),'yaw':0,'pitch':pitch,'walk':0.3}
    items=C.turtle_items(kp)+[{'type':'box','pos':(0,-0.05,0),'size':(20,0.1,20),'color':(120,120,120)}] if False else C.turtle_items(kp)
    cam={'pos':(8,1,1),'target':(0,0.6,1),'fov':40}
    ims.append(R.render({'cam':cam,'items':items,**look('day',center=(0,0,0))}))
    print(pitch, C.turtle_head(kp))
sh=Image.new('RGB',(360*len(ims),640))
for i,im in enumerate(ims): sh.paste(im,(i*360,0))
sh.save('/home/user/xolefray/pirate-token/tests/anim_d/kev_test.png')
