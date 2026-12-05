import sys, itertools; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D, avatar as A, set_shop as SH
mp=D.milo_shop(59.0,'nervous_smile'); mp['arm_r']=(135,-8)
kp=D.kevin_shop(59.0)
f=A.hand_matrix('milo',mp,'r')[:3,3]; ph=D.add(f,(-0.1,0.8,-0.5))
for cx,cy,ty,fov in itertools.product((0.0,),(4.7,5.0,5.3),(5.25,5.4,5.55),(44,)):
    cam={'pos':(cx,cy,-285.5),'target':(cx,ty,-299.4),'fov':fov}
    fp=D.face_px(cam,'milo',mp); kv=D.kevin_px(cam,kp)
    hb=project(cam,(0,9.85,-306.6))[1]; ht=project(cam,(0,12.25,-306.6))[1]
    so=project(cam,SH.SOLD_C)[:2]
    fr=project(cam,D.add(f,(0.55,0,0)))[0]; kl=project(cam,D.add(kp['pos'],(-1.15,0.3,0)))[0]; kr=project(cam,D.add(kp['pos'],(1.15,0.3,0)))[0]
    kb=project(cam,D.add(kp['pos'],(0,0,1.0)))[1]
    print(cx,cy,ty,fov,'face',fp,'kevhead',kv[0],'kevLR',round(kl),round(kr),'kevbot',round(kb),'hdr',round(ht),round(hb),'sold',[round(v) for v in so],'fistR',round(fr))
