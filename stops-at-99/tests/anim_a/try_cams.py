import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99'); sys.path.insert(0,'/home/user/xolefray/stops-at-99/tests/anim_a')
from solve import solve
import shots_a as S, avatar as A, props_food as F
from engine import Renderer
from world import look
from PIL import Image
R=Renderer(270,480)
hc=S.BAKER_HC
opts=eval(sys.argv[1]); ims=[]
rig=F.cake_rig(S.PIC_POS,S.PIC_YAW,0.12,0.5,bird=True)
for o in opts:
    c=solve(hc,*o)
    pose=dict(rig['pose'],face='scream',sweat=3,mouth=0.8,head_pitch=-12)
    fr={'cam':c,'items':S.town()+rig['items']+S.DRESS+A.avatar_items('baker',pose),**look('day',center=F.FOOD['baker'],radius=22)}
    ims.append(R.render(fr)); print(o,c,S.face_px(c,'baker',pose))
W=Image.new('RGB',(272*len(ims),480))
for i,im in enumerate(ims): W.paste(im,(272*i,0))
W.save('/home/user/xolefray/stops-at-99/tests/anim_a/try.png')
