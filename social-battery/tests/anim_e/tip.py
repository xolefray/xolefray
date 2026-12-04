import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import shots_e as E, avatar as A, set_yard as Y
from engine import Renderer
from world import look
from PIL import Image
R=Renderer(540,960); ims=[]
c=dict(E.C_14); c['fov']=45.5
ks=[float(a) for a in sys.argv[1:]] or [0,0.25,0.5,0.75,1]
for k in ks:
    items=Y.yard_items()+A.avatar_items('milo',E.milo_statue())+A.avatar_items('maya',E.maya_tip(k))
    im=R.render({'cam':c,'items':items,**look('yard',center=(6,0,0.5),radius=26)})
    ims.append(im.crop((0,250,540,800)))
W=Image.new('RGB',(545*len(ims),550))
for i,im in enumerate(ims): W.paste(im,(i*545,0))
W.save('/home/user/xolefray/social-battery/tests/anim_e/tip.png')
