import sys, itertools; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D, avatar as A, set_shop as SH
D.PLINTH=(-1.75,0.0,-298.3); D.PLINTH_H=3.45
mp=D.milo_shop(59.0,'nervous_smile'); mp['arm_r']=(100,-14)
kp=D.kevin_shop(59.0)
f=A.hand_matrix('milo',mp,'r')[:3,3]; ph=D.add(f,(-0.1,0.8,-0.5))
for cy,ty,cx in itertools.product((5.3,5.5,5.7),(5.1,5.25),(-0.3,-0.5)):
    cam={'pos':(cx,cy,-285.5),'target':(cx,ty,-299.4),'fov':42}
    fp=D.face_px(cam,'milo',mp); kv=D.kevin_px(cam,kp)
    hb=project(cam,(0,9.3,-306.9))[1]; ht=project(cam,(0,11.5,-306.9))[1]
    so=project(cam,SH.SOLD_C)[:2]
    phx=project(cam,D.add(ph,(0.5,0,0)))[0]; kl=project(cam,D.add(kp['pos'],(-1.15,0.3,0)))[0]; kr=project(cam,D.add(kp['pos'],(1.15,0.3,0)))[0]
    kb=project(cam,D.add(kp['pos'],(0,0,1.0)))[1]
    print(cy,ty,cx,'face',fp,'kevhead',kv[0],'kevLR',round(kl),round(kr),'kevbot',round(kb),'hdr',round(ht),round(hb),'sold',[round(v) for v in so],'phoneR',round(phx))
