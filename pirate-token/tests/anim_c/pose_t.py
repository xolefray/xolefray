import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import Renderer
import avatar as A, props_pt as PT, set_town as T
from world import look
from PIL import Image
R=Renderer(540,960); out=[]
cam={'pos':(0,3.5,14),'target':(0,3,0),'fov':40}
for off in (-40,-20,20,40):
    for ph in (0.0,0.15):
        q=PT.swing_pose({'pos':(0,0,0),'yaw':off,'face':'determined'},ph)
        items=list(T.town_items())+A.avatar_items('milo',q)+PT.prop('helmet',m=PT.helmet_m('milo',q))
        out.append(R.render({'cam':cam,'items':items,**look('gold',center=(0,0,0))}))
s=Image.new('RGB',(270*len(out),480))
for i,im in enumerate(out): s.paste(im.resize((270,480)),(270*i,0))
s.save('pose_t.png')
